/**
 *  Regression tests for what a cluster does when backends come and go.
 *
 *  These are separate from RunTests because they are slow rather than because
 *  they are optional: most of the time here is spent waiting for sputnik to
 *  notice a backend leaving and coming back, and for a stalled backend to be
 *  timed out. `make test` stays fast; run these with `make cluster-test`.
 *
 *  What they are guarding, all of which has been broken at some point:
 *
 *    - connections to backends are actually reused, and stay reused across a
 *      backend leaving and rejoining the cluster;
 *    - a backend that stops answering is given up on after backend.timeout,
 *      rather than holding a request handler thread forever;
 *    - a request that cannot be served is answered with a framed HTTP error,
 *      not by dropping the client connection - which with keep-alive would take
 *      whatever else the client had queued on it down as well.
 */

#include "TestHarness.h"
#include <boost/algorithm/string.hpp>
#include <macgyver/AnsiEscapeCodes.h>
#include <macgyver/Exception.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <poll.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdio>
#include <exception>
#include <filesystem>
#include <fstream>
#include <functional>
#include <initializer_list>
#include <iostream>
#include <map>
#include <ratio>
#include <set>
#include <signal.h>
#include <sstream>
#include <string>
#include <thread>
#include <tuple>
#include <unistd.h>
#include <utility>
#include <vector>

namespace ba = boost::algorithm;

using namespace TestHarness;

namespace
{
// A cheap query every test backend can answer
const char* const test_query =
    "/timeseries?starttime=200808051200&places=Helsinki&param=name,time";

// Must match "backend.timeout" in cnf/plugins/frontend_cluster.conf
const int backend_timeout_seconds = 8;

// How long any single request here may take before it counts as unanswered. The
// point of several of these tests is that the frontend gives up on a backend
// that has stopped talking, so a request that never comes back has to fail the
// test rather than hang the run - which is exactly what it used to do.
//
// Deliberately far beyond anything correct behaviour can produce, and far beyond
// the ceiling the stall test asserts. A regression has to land unmistakably on
// the wrong side of that ceiling even on a slow machine; a margin of a second or
// two would make the test's verdict a matter of scheduling luck.
const int request_timeout_seconds = 40;

// A request that took at least this long waited on the stalled backend rather
// than being served normally. Set from the backend timeout rather than from some
// small number of seconds, so that a merely slow machine cannot be mistaken for
// a stalled backend.
const int stalled_request_threshold_seconds = backend_timeout_seconds - 2;

// The frontend must give up within this. Well clear of the timeout it should be
// honouring, and well clear of the client's own patience above.
const int give_up_ceiling_seconds = backend_timeout_seconds + 10;

std::string get(int port, const std::string& target, const std::string& extra_headers = "")
{
    return http_get(port, target, extra_headers, request_timeout_seconds);
}

// From the admin block of the test configs. Not a secret, and not meant to be.
const char* const admin_user = "admin";
const char* const admin_password = "admin";

const bool is_tty = isatty(fileno(stdout));
const std::string fg_red = is_tty ? ANSI_FG_RED : "";
const std::string fg_green = is_tty ? ANSI_FG_GREEN : "";
const std::string fg_default = is_tty ? ANSI_FG_DEFAULT : "";

/*!
 *  \brief Print the tail of the frontend's log
 *
 *  A failure here is usually about what the frontend did or failed to do, and on
 *  a CI runner the log is an artifact somebody has to go and find - by which time
 *  the question is cold. Put it where the failure is.
 */
void show_frontend_log(int lines = 25)
{
    std::ifstream log("log/cluster-frontend.log");
    if (!log)
    {
        return;
    }

    std::vector<std::string> tail;
    std::string line;
    while (std::getline(log, line))
    {
        tail.push_back(line);
        if (static_cast<int>(tail.size()) > lines)
        {
            tail.erase(tail.begin());
        }
    }

    std::cout << "        --- last " << tail.size() << " lines of log/cluster-frontend.log:"
              << std::endl;
    for (const auto& text : tail)
    {
        std::cout << "        | " << text << std::endl;
    }
}

void report(const std::string& name, bool ok, const std::string& detail = "")
{
    std::cout << "  " << (ok ? fg_green + "PASS" : fg_red + "FAIL") << fg_default << "  " << name;
    if (!detail.empty())
    {
        std::cout << " (" << detail << ")";
    }
    std::cout << std::endl;

    if (!ok)
    {
        show_frontend_log();
    }
}

/*!
 *  \brief Ask an admin request for output that does not depend on the formatter
 *
 *  Admin tables default to the "debug" formatter, which is styled HTML. Parsing
 *  that means depending on which spine version rendered it: a `<td>` that gains
 *  an attribute silently yields nothing, and a counter that could not be read
 *  looks exactly like a counter that is zero. "ascii" is one "name value" line
 *  per row and has nothing to differ about.
 */
std::string admin_request(int port, const std::string& what, const std::string& format = "")
{
    const std::string target = "/admin?what=" + what + (format.empty() ? "" : "&format=" + format);
    return get(port, target, basic_auth_header(admin_user, admin_password));
}

/**
 *  Pull the name/value pairs out of an admin table asked for in ascii, where
 *  each row is "some name<space>value" and the value is the last field.
 */
std::map<std::string, long> parse_admin_table(const std::string& response)
{
    std::map<std::string, long> values;

    const std::size_t body_start = response.find("\r\n\r\n");
    std::istringstream body(body_start == std::string::npos ? response
                                                           : response.substr(body_start + 4));

    std::string line;
    while (std::getline(body, line))
    {
        const std::size_t split = line.find_last_of(' ');
        if (split == std::string::npos)
        {
            continue;
        }

        try
        {
            values[line.substr(0, split)] = std::stol(line.substr(split + 1));
        }
        catch (...)
        {
            // Not a number, so not one of the counters we are after
        }
    }

    return values;
}

/*!
 *  A pool counter, or -1 when the admin reply could not be read at all - which is
 *  worth telling apart from a counter that is genuinely zero, since subtracting
 *  two unreadable counters gives a plausible-looking nought.
 */
long pool_counter(int frontend_port, const std::string& name)
{
    const std::string response = admin_request(frontend_port, "backendconnections", "ascii");
    const auto values = parse_admin_table(response);
    const auto pos = values.find(name);

    if (pos == values.end())
    {
        std::cout << "  (could not read '" << name << "' from the admin reply: "
                  << (response.empty() ? "<no response>" : response.substr(0, 200)) << ")"
                  << std::endl;
        return -1;
    }

    return pos->second;
}

/**
 *  The backends the frontend currently believes in.
 */
std::set<std::string> known_backends(int frontend_port)
{
    const std::string response = get(frontend_port, "/admin?what=backends");

    std::set<std::string> backends;
    for (const char* name : {"test-backend-1", "test-backend-2"})
    {
        if (response.find(name) != std::string::npos)
        {
            backends.insert(name);
        }
    }
    return backends;
}

struct Traffic
{
    int requests = 0;
    int not_ok = 0;      // Answered, but not with 200
    int dropped = 0;     // Not answered at all: the connection was dropped
};

/**
 *  Keep serving traffic until the condition holds or the deadline passes.
 *
 *  The traffic is the point of the exercise as much as the waiting is: what
 *  matters about a backend leaving the cluster is what the clients see while it
 *  happens.
 */
bool serve_until(int frontend_port,
                 int max_wait_seconds,
                 const std::function<bool()>& done,
                 Traffic& traffic)
{
    const auto deadline =
        std::chrono::steady_clock::now() + std::chrono::seconds(max_wait_seconds);

    while (std::chrono::steady_clock::now() < deadline)
    {
        if (done())
        {
            return true;
        }

        const int status = http_status_code(get(frontend_port, test_query));
        ++traffic.requests;
        if (status < 0)
        {
            ++traffic.dropped;
        }
        else if (status != 200)
        {
            ++traffic.not_ok;
        }

        std::this_thread::sleep_for(std::chrono::milliseconds(200));
    }

    return done();
}

std::string describe(const Traffic& traffic)
{
    return std::to_string(traffic.requests) + " requests, " + std::to_string(traffic.not_ok) +
           " not 200, " + std::to_string(traffic.dropped) + " dropped";
}

// ----------------------------------------------------------------------

bool test_connections_are_reused(int frontend_port)
{
    const long before = pool_counter(frontend_port, "connections reused");
    const long opened_before = pool_counter(frontend_port, "connections opened");

    const int request_count = 20;
    for (int i = 0; i < request_count; i++)
    {
        if (http_status_code(get(frontend_port, test_query)) != 200)
        {
            report("backend connections are reused", false, "a warm-up request did not return 200");
            return false;
        }
    }

    const long reused = pool_counter(frontend_port, "connections reused") - before;
    const long opened = pool_counter(frontend_port, "connections opened") - opened_before;

    // Each request is at least one backend exchange, and two when the frontend
    // cache misses and has to ask for the content as well - so the bound is set
    // by the cheaper case, which holds whether or not the cache is answering.
    // Whatever the mix, two backends need no more than a connection each.
    const bool ok = reused >= request_count / 2 && opened <= 4;
    report("backend connections are reused",
           ok,
           std::to_string(reused) + " reused, " + std::to_string(opened) + " opened");
    return ok;
}

bool test_paused_backend_is_drained_and_restored(int frontend_port, int backend_port)
{
    Traffic traffic;

    admin_request(backend_port, "pause");

    const bool drained = serve_until(
        frontend_port,
        60,
        [&] { return known_backends(frontend_port).count("test-backend-1") == 0; },
        traffic);

    admin_request(backend_port, "continue");

    const bool restored = serve_until(
        frontend_port,
        60,
        [&] { return known_backends(frontend_port).size() == 2; },
        traffic);

    // Pausing a backend is how an operator takes one out of the pool, so it must
    // cost the clients nothing at all.
    const bool ok = drained && restored && traffic.not_ok == 0 && traffic.dropped == 0;
    report("a paused backend is drained and restored",
           ok,
           (drained ? "" : "never drained; ") + std::string(restored ? "" : "never restored; ") +
               describe(traffic));
    return ok;
}

/**
 *  Stops a process for as long as it is alive, and resumes it whatever happens -
 *  including on an exception. A backend left stopped would make the outer cleanup
 *  block in waitpid() forever.
 */
class StoppedProcess
{
   public:
    explicit StoppedProcess(pid_t pid) : itsPid(pid) { kill(itsPid, SIGSTOP); }
    ~StoppedProcess() { kill(itsPid, SIGCONT); }

    StoppedProcess(const StoppedProcess&) = delete;
    StoppedProcess& operator=(const StoppedProcess&) = delete;

   private:
    pid_t itsPid;
};

bool test_stalled_backend_is_timed_out(int frontend_port, pid_t backend_pid)
{
    // A stopped process still has its listening socket, so the frontend connects
    // and writes happily and then hears nothing back - which is what a wedged
    // backend looks like, and what the backend timeout exists for.
    StoppedProcess stopped(backend_pid);

    double longest = 0;
    int longest_status = 0;
    bool found = false;

    for (int i = 0; i < 25 && !found; i++)
    {
        const auto start = std::chrono::steady_clock::now();
        const int status = http_status_code(get(frontend_port, test_query));
        const double seconds =
            std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();

        if (seconds >= stalled_request_threshold_seconds)
        {
            found = true;
            longest = seconds;
            longest_status = status;
        }
    }

    if (!found)
    {
        report("a stalled backend is timed out",
               false,
               "no request was routed to the stalled backend");
        return false;
    }

    // Tell "the frontend never gave up" apart from "this client ran out of
    // patience first". They look identical - no status, a long wait - and only the
    // first is a defect. A starved runner produces the second, and reading it as
    // the first is what made an earlier CI failure unexplainable.
    if (longest >= request_timeout_seconds - 1.0)
    {
        report("a stalled backend is timed out",
               false,
               "inconclusive: this client gave up after " + std::to_string(longest).substr(0, 5) +
                   " s, its own limit, so what the frontend would have done is unknown. Either it "
                   "never gave up, or the machine is too loaded to tell.");
        return false;
    }

    // It must give up close to the configured timeout - not never, which is what
    // it did while the timer was never re-armed - and the client must get a
    // framed error rather than a dropped connection.
    const bool timely = longest <= give_up_ceiling_seconds;
    const bool answered = longest_status > 0;

    const bool ok = timely && answered;
    report("a stalled backend is timed out",
           ok,
           "gave up after " + std::to_string(longest).substr(0, 5) + " s with status " +
               std::to_string(longest_status));
    return ok;
}

bool test_dead_backend_is_answered_not_dropped(int frontend_port, pid_t backend_pid)
{
    // SIGKILL rather than SIGTERM: a backend that crashes gets no chance to close
    // its connections, so the frontend is left holding pooled ones that are gone.
    kill(backend_pid, SIGKILL);
    waitpid(backend_pid, nullptr, 0);

    Traffic traffic;
    int timed_out = 0;
    for (int i = 0; i < 30; i++)
    {
        const auto start = std::chrono::steady_clock::now();
        const int status = http_status_code(get(frontend_port, test_query));
        const double seconds =
            std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();

        ++traffic.requests;
        if (status < 0)
        {
            // An empty reply because the connection was dropped is the defect this
            // test is about. An empty reply because this client stopped waiting is
            // a starved machine, and saying so beats blaming the frontend.
            if (seconds >= request_timeout_seconds - 1.0)
            {
                ++timed_out;
            }
            else
            {
                ++traffic.dropped;
            }

            // The point is already made, and each unanswered request costs the
            // full client timeout. Thirty of those would outlast the alarm and
            // turn a clean failure back into a killed run.
            if (traffic.dropped + timed_out >= 3)
            {
                break;
            }
        }
        else if (status != 200)
        {
            ++traffic.not_ok;
        }
    }

    int recovered = 0;
    for (int i = 0; i < 5; i++)
    {
        if (http_status_code(get(frontend_port, test_query)) == 200)
        {
            ++recovered;
        }
    }

    // Losing the request that was in flight is by design - it is not resent, in
    // case the request is what killed the backend. Losing the connection is not:
    // the client has to get an answer it can read.
    const bool ok = traffic.dropped == 0 && timed_out == 0 && recovered == 5;
    report("a dead backend is answered, not dropped",
           ok,
           describe(traffic) + ", " + std::to_string(recovered) + "/5 recovered" +
               (timed_out > 0 ? ", " + std::to_string(timed_out) +
                                    " inconclusive: this client gave up first, so the machine may "
                                    "simply be too loaded to tell"
                              : ""));
    return ok;
}

/*!
 * \brief A small proxied response must not sit waiting for an ACK
 *
 * A response is written in more than one piece - the head, then the content, and
 * a streamed one in as many pieces as it arrives in. With Nagle's algorithm on
 * the server's socket, the second small piece waits for the client to
 * acknowledge the first, and a client's delayed ACK takes 40 ms on Linux.
 *
 * Nothing showed this until connections became persistent, because the close
 * after each response pushed the pending bytes out with the FIN. Measured on a
 * 1 kB proxied response over a kept-alive connection: 43 ms per request and 181
 * requests/s, against 0.9 ms and 8900 requests/s once the server sets
 * TCP_NODELAY. It needs a keep-alive connection to see at all, which is why this
 * lives here and not among the request/response comparisons.
 */
/*!
 *  Median time for the same request repeated over one kept-alive connection, or
 *  a negative number if any of them did not return 200.
 */
double median_request_milliseconds(int port, int count, bool quick_ack = false)
{
    HttpConnection connection;
    if (!connection.open(port, request_timeout_seconds, quick_ack))
    {
        return -1;
    }

    std::vector<double> milliseconds;
    for (int i = 0; i < count; i++)
    {
        std::size_t bytes = 0;
        const auto start = std::chrono::steady_clock::now();
        const int status = connection.get(test_query, bytes);
        milliseconds.push_back(
            std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start)
                .count());

        if (status != 200)
        {
            return -1;
        }
    }

    std::sort(milliseconds.begin(), milliseconds.end());
    return milliseconds[milliseconds.size() / 2];
}

bool test_small_response_is_not_delayed(int frontend_port)
{
    // The same exchange measured twice over the frontend: once letting this client
    // delay its ACKs as any client does, once with TCP_QUICKACK forcing them out
    // immediately. Only the ACK wait differs between the two runs, so the gap
    // between them *is* the wait - and being a kernel timer rather than work, it
    // does not grow when the machine is loaded.
    //
    // That matters. Comparing the frontend against a backend, or against a fixed
    // number of milliseconds, both looked fine here and both failed under
    // contention: a healthy proxied request measured 0.7 ms idle and 30 ms with
    // the CPUs oversubscribed, which no fixed line survives.
    const double delayed = median_request_milliseconds(frontend_port, 20, false);
    const double immediate = median_request_milliseconds(frontend_port, 20, true);

    if (delayed < 0 || immediate < 0)
    {
        report("a small response is not held for an ACK", false, "a request did not return 200");
        return false;
    }

    const double waited = delayed - immediate;

    // Half the 40 ms a delayed ACK costs on Linux. Nothing legitimate lives here.
    const bool ok = waited < 20.0;
    report("a small response is not held for an ACK",
           ok,
           std::to_string(delayed).substr(0, 5) + " ms, and " +
               std::to_string(immediate).substr(0, 5) + " ms with the client's delayed ACK off" +
               (ok ? "" : " - does this server set TCP_NODELAY on accepted sockets?"));
    return ok;
}

/*!
 *  Strip chunk framing. Enough for a well-formed reply, which is all these tests
 *  need: a malformed one shows up as a length that does not match.
 */
std::string decode_chunked(const std::string& body)
{
    std::string decoded;
    std::size_t pos = 0;

    while (pos < body.size())
    {
        const std::size_t eol = body.find("\r\n", pos);
        if (eol == std::string::npos)
        {
            break;
        }

        std::size_t size = 0;
        try
        {
            size = std::stoul(body.substr(pos, eol - pos), nullptr, 16);
        }
        catch (...)
        {
            break;
        }

        if (size == 0)
        {
            break;
        }

        decoded.append(body, eol + 2, size);
        pos = eol + 2 + size + 2;
    }

    return decoded;
}

bool is_chunked(const std::string& response)
{
    const std::size_t head_end = response.find("\r\n\r\n");
    const std::string head = ba::to_lower_copy(response.substr(0, head_end));
    return head.find("transfer-encoding: chunked") != std::string::npos;
}

/*!
 * \brief A chunked response reaches the client whole
 *
 * The only chunked response either repo can produce: /streamtest in the test
 * plugin streams without announcing a length, so the server has to frame it with
 * Transfer-Encoding. That makes this the one test covering the server's chunked
 * reply path, on both hops, and the frontend's chunked body decoder against a
 * real backend rather than a unit test's fixtures.
 *
 * Compared against the same request straight to the backend, so nothing has to be
 * committed as a fixture and the chunk boundaries are free to differ - which they
 * do, since the frontend re-frames what it forwards.
 */
// ----------------------------------------------------------------------

bool test_chunked_response_survives_the_proxy(int frontend_port, int backend_port)
{
    const std::string target = "/streamtest?chunks=8&size=32768";
    const std::size_t expected = 8 * 32768;

    const std::string direct = get(backend_port, target);
    const std::string proxied = get(frontend_port, target);

    if (!is_chunked(direct) || !is_chunked(proxied))
    {
        report("a chunked response survives the proxy",
               false,
               std::string("not chunked: backend ") + (is_chunked(direct) ? "yes" : "no") +
                   ", frontend " + (is_chunked(proxied) ? "yes" : "no"));
        return false;
    }

    const std::string direct_body = decode_chunked(extract_http_body(direct));
    const std::string proxied_body = decode_chunked(extract_http_body(proxied));

    const bool ok = direct_body.size() == expected && proxied_body == direct_body;
    report("a chunked response survives the proxy",
           ok,
           std::to_string(proxied_body.size()) + " of " + std::to_string(expected) +
               " bytes, " + (proxied_body == direct_body ? "identical to" : "DIFFERENT from") +
               " the backend's");
    return ok;
}

// ----------------------------------------------------------------------
/*!
 * The frontend serves the API catalog of the cluster: the catalogs of the
 * backends merged, with URLs pointing to the frontend.
 */
// ----------------------------------------------------------------------

bool test_api_catalog(int frontend_port)
{
  const auto body = [](const std::string& response)
  {
    const auto pos = response.find("\r\n\r\n");
    return pos == std::string::npos ? std::string() : response.substr(pos + 4);
  };

  const auto linkset = get(frontend_port, "/.well-known/api-catalog");
  const auto text = body(linkset);
  bool ok = http_status_code(linkset) == 200 &&
            ba::icontains(linkset, "content-type: application/linkset+json") &&
            ba::icontains(linkset, "rel=\"api-catalog\"");

  // Both backends serve EDR and TimeSeries: each API is listed once
  const auto count = [&text](const std::string& what)
  {
    std::size_t n = 0;
    for (auto pos = text.find(what); pos != std::string::npos; pos = text.find(what, pos + 1))
      ++n;
    return n;
  };
  ok = ok && count("\"href\":\"http://localhost/edr\",") == 1 &&
       count("\"href\":\"http://localhost/timeseries\",") == 1 &&
       text.find("\"href\":\"http://localhost/timeseries/api\"") != std::string::npos;
  report("API catalog lists the APIs of the backends once", ok, text.substr(0, 300));

  const auto api = get(frontend_port, "/api");
  const bool same = http_status_code(api) == 200 && body(api) == text;
  report("/api is the API catalog", same, body(api).substr(0, 200));

  const auto page = get(frontend_port, "/api", "Accept: text/html\r\n");
  const bool html = http_status_code(page) == 200 &&
                    ba::icontains(page, "content-type: text/html") &&
                    page.find("href=\"edr/api/docs\"") != std::string::npos &&
                    page.find("href=\"timeseries/api/docs\"") != std::string::npos;
  report("API catalog page", html, body(page).substr(0, 200));

  const auto docs = get(frontend_port, "/api/docs");
  const bool selector = http_status_code(docs) == 200 &&
                        docs.find("\"url\":\"../edr/api\"") != std::string::npos &&
                        docs.find("\"url\":\"../timeseries/api\"") != std::string::npos;
  report("documentation page of all APIs", selector, body(docs).substr(0, 200));

  const auto file = get(frontend_port, "/api/docs/smartmet-swagger-ui.js");
  const bool served = http_status_code(file) == 200;
  report("documentation files", served, file.substr(0, 100));

  // The definitions themselves come from the backends
  const auto definition = get(frontend_port, "/edr/api");
  const bool forwarded = http_status_code(definition) == 200 &&
                         ba::icontains(definition, "application/vnd.oai.openapi+json");
  report("API definitions are forwarded to the backends", forwarded, definition.substr(0, 200));

  return ok && same && html && selector && served && forwarded;
}

// ----------------------------------------------------------------------
/*!
 * \brief A backend that ends its responses by closing the connection
 *
 * A smartmetd always frames its responses with Content-Length or chunked
 * encoding, so a response whose body ends only when the backend closes needs a
 * backend of our own. It announces itself to the frontend the way sputnik does,
 * answering the discovery requests sent to the extra UDP listener of
 * cnf/engines/sputnik/frontend_cluster.conf, and serves "/closetest": the ETag
 * probe with a 204, the content with an ETag, no Content-Length and only part of
 * the body before it closes - which is all a backend dying mid-response looks
 * like when the body has no framing.
 */
// ----------------------------------------------------------------------

const char* const close_backend_name = "test-backend-close";
const int close_backend_udp_port = 31339;  // Listed in frontend_cluster.conf

void put_varint(std::string& out, unsigned long value)
{
    while (value >= 0x80)
    {
        out += static_cast<char>((value & 0x7F) | 0x80);
        value >>= 7;
    }
    out += static_cast<char>(value);
}

void put_varint_field(std::string& out, int field, unsigned long value)
{
    put_varint(out, static_cast<unsigned long>(field) << 3);
    put_varint(out, value);
}

void put_bytes_field(std::string& out, int field, const std::string& value)
{
    put_varint(out, (static_cast<unsigned long>(field) << 3) | 2);
    put_varint(out, value.size());
    out += value;
}

/*!
 * The sequence number (field 3) of a discovery request, or -1.
 */
long discovery_sequence(const std::string& message)
{
    std::size_t pos = 0;
    auto varint = [&](unsigned long& value)
    {
        value = 0;
        for (int shift = 0; pos < message.size() && shift < 64; shift += 7)
        {
            const auto byte = static_cast<unsigned char>(message[pos++]);
            value |= static_cast<unsigned long>(byte & 0x7F) << shift;
            if ((byte & 0x80) == 0)
            {
                return true;
            }
        }
        return false;
    };

    while (pos < message.size())
    {
        unsigned long key = 0;
        unsigned long value = 0;
        if (!varint(key))
        {
            return -1;
        }
        switch (key & 7)
        {
            case 0:
                if (!varint(value))
                {
                    return -1;
                }
                if ((key >> 3) == 3)
                {
                    return static_cast<long>(value);
                }
                break;
            case 2:
                if (!varint(value))
                {
                    return -1;
                }
                pos += value;
                break;
            case 5:
                pos += 4;
                break;
            default:
                return -1;
        }
    }
    return -1;
}

std::string discovery_reply(long sequence, int http_port)
{
    std::string host;
    put_bytes_field(host, 1, "127.0.0.1");
    put_varint_field(host, 2, static_cast<unsigned long>(http_port));
    put_bytes_field(host, 3, "close-delimited test backend");
    host += static_cast<char>((4 << 3) | 5);  // load, a float 0
    host += std::string(4, '\0');
    put_varint_field(host, 5, 0);  // throttle

    std::string service;
    put_bytes_field(service, 1, "/closetest");
    put_varint_field(service, 2, 0);
    put_varint_field(service, 4, 0);
    put_varint_field(service, 5, 0);

    std::string reply;
    put_bytes_field(reply, 1, close_backend_name);
    put_varint_field(reply, 2, 1);  // SERVICE_DISCOVERY_REPLY
    put_varint_field(reply, 3, static_cast<unsigned long>(sequence));
    put_bytes_field(reply, 4, host);
    put_bytes_field(reply, 8, service);
    return reply;
}

class CloseDelimitedBackend
{
 public:
    CloseDelimitedBackend() = default;
    CloseDelimitedBackend(const CloseDelimitedBackend& other) = delete;
    CloseDelimitedBackend& operator=(const CloseDelimitedBackend& other) = delete;

    ~CloseDelimitedBackend() { stop(); }

    bool start()
    {
        itsTcp = socket(AF_INET, SOCK_STREAM, 0);
        itsUdp = socket(AF_INET, SOCK_DGRAM, 0);
        if (itsTcp < 0 || itsUdp < 0)
        {
            return false;
        }

        const int yes = 1;
        setsockopt(itsUdp, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof(yes));

        sockaddr_in address{};
        address.sin_family = AF_INET;
        address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        address.sin_port = 0;
        socklen_t length = sizeof(address);
        if (bind(itsTcp, reinterpret_cast<sockaddr*>(&address), sizeof(address)) != 0 ||
            listen(itsTcp, 16) != 0 ||
            getsockname(itsTcp, reinterpret_cast<sockaddr*>(&address), &length) != 0)
        {
            return false;
        }
        itsHttpPort = ntohs(address.sin_port);

        address.sin_port = htons(close_backend_udp_port);
        if (bind(itsUdp, reinterpret_cast<sockaddr*>(&address), sizeof(address)) != 0)
        {
            return false;
        }

        itsThread = std::thread([this] { run(); });
        return true;
    }

    void stop()
    {
        itsStop = true;
        if (itsThread.joinable())
        {
            itsThread.join();
        }
        if (itsTcp >= 0)
        {
            close(itsTcp);
            itsTcp = -1;
        }
        if (itsUdp >= 0)
        {
            close(itsUdp);
            itsUdp = -1;
        }
    }

    // How many times the content was asked for, as opposed to the ETag probe
    int contentRequests() const { return itsContentRequests; }

    static const std::string& fullBody()
    {
        static const std::string body(4000, 'x');
        return body;
    }

 private:
    void run()
    {
        while (!itsStop)
        {
            pollfd fds[2] = {{itsUdp, POLLIN, 0}, {itsTcp, POLLIN, 0}};
            if (poll(fds, 2, 100) <= 0)
            {
                continue;
            }

            if ((fds[0].revents & POLLIN) != 0)
            {
                answerDiscovery();
            }
            if ((fds[1].revents & POLLIN) != 0)
            {
                const int fd = accept(itsTcp, nullptr, nullptr);
                if (fd >= 0)
                {
                    serve(fd);
                    close(fd);
                }
            }
        }
    }

    void answerDiscovery()
    {
        char buffer[4096];
        sockaddr_in sender{};
        socklen_t length = sizeof(sender);
        const auto n = recvfrom(
            itsUdp, buffer, sizeof(buffer), 0, reinterpret_cast<sockaddr*>(&sender), &length);
        if (n <= 0)
        {
            return;
        }

        const long sequence = discovery_sequence(std::string(buffer, static_cast<std::size_t>(n)));
        if (sequence < 0)
        {
            return;
        }

        const std::string reply = discovery_reply(sequence, itsHttpPort);
        (void)sendto(itsUdp,
                     reply.data(),
                     reply.size(),
                     0,
                     reinterpret_cast<sockaddr*>(&sender),
                     length);
    }

    void serve(int fd)
    {
        timeval timeout{5, 0};
        setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout));

        std::string request;
        char buffer[4096];
        while (request.find("\r\n\r\n") == std::string::npos)
        {
            const auto n = recv(fd, buffer, sizeof(buffer), 0);
            if (n <= 0)
            {
                return;
            }
            request.append(buffer, static_cast<std::size_t>(n));
        }

        std::string response;
        if (request.rfind("GET /closetest", 0) != 0)
        {
            response = "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
        }
        else if (ba::icontains(request, "\r\nX-Request-ETag:"))
        {
            response =
                "HTTP/1.1 204 No Content\r\nETag: \"closetest\"\r\nConnection: close\r\n\r\n";
        }
        else
        {
            ++itsContentRequests;
            // Only half of the body before the connection goes down
            response =
                "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nETag: \"closetest\"\r\n"
                "Connection: close\r\n\r\n" +
                fullBody().substr(0, fullBody().size() / 2);
        }

        std::size_t sent = 0;
        while (sent < response.size())
        {
            const auto n = send(fd, response.data() + sent, response.size() - sent, MSG_NOSIGNAL);
            if (n <= 0)
            {
                return;
            }
            sent += static_cast<std::size_t>(n);
        }
    }

    int itsTcp = -1;
    int itsUdp = -1;
    int itsHttpPort = 0;
    std::atomic<bool> itsStop{false};
    std::atomic<int> itsContentRequests{0};
    std::thread itsThread;
};

/*!
 * \brief A response whose end is only the backend closing is not cached
 *
 * Without Content-Length or chunked framing a body cut short by the backend
 * going down cannot be told from a complete one, so caching it would serve the
 * truncated body to everybody asking for the same ETag afterwards.
 */
bool test_close_delimited_response_is_not_cached(int frontend_port)
{
    const std::string name = "a close-delimited response is not cached";

    CloseDelimitedBackend backend;
    if (!backend.start())
    {
        report(name, false, "could not start the close-delimited backend");
        return false;
    }

    // Wait for sputnik to pick it up
    bool known = false;
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(30);
    while (!known && std::chrono::steady_clock::now() < deadline)
    {
        known = get(frontend_port, "/admin?what=backends&service=closetest")
                    .find(close_backend_name) != std::string::npos;
        if (!known)
        {
            std::this_thread::sleep_for(std::chrono::milliseconds(200));
        }
    }
    if (!known)
    {
        report(name, false, "the frontend never learned of the close-delimited backend");
        return false;
    }

    const std::string first = get(frontend_port, "/closetest");
    const std::string second = get(frontend_port, "/closetest");
    const int asked = backend.contentRequests();

    backend.stop();

    const bool ok =
        http_status_code(first) == 200 && http_status_code(second) == 200 && asked == 2;
    report(name,
           ok,
           "the backend was asked for the content " + std::to_string(asked) +
               " times for 2 requests, statuses " + std::to_string(http_status_code(first)) +
               " and " + std::to_string(http_status_code(second)));
    return ok;
}

bool wait_for_all_backends(int frontend_port, int max_wait_seconds = 60)
{
    Traffic ignored;
    const bool ok = serve_until(
        frontend_port, max_wait_seconds, [&] { return known_backends(frontend_port).size() == 2; },
        ignored);
    if (!ok)
    {
        std::cout << "  (both backends did not return to the cluster in time)" << std::endl;
    }
    return ok;
}

}  // namespace

int main()
{
    std::vector<std::pair<pid_t, int>> backends;
    pid_t frontend_pid = 1;
    int frontend_port = -1;

    // These tests spend most of their time waiting, so give them room, but never
    // let a hung one wait forever.
    alarm(600);

    try
    {
        std::filesystem::create_directories("log/b1");
        std::filesystem::create_directories("log/b2");
        std::filesystem::create_directories("log/cluster");

        backends = start_backends({"cnf/reactor_backend1.conf", "cnf/reactor_backend2.conf"},
                                  "log/cluster-backend");

        for (const auto& [pid, port] : backends)
        {
            (void)pid;
            wait_for_ready(port, "Backend");
        }

        std::tie(frontend_pid, frontend_port) =
            start_frontend("cnf/reactor_frontend_cluster.conf", "log/cluster-frontend.log");
        wait_for_ready(frontend_port, "Frontend");

        // The frontend is ready before it has heard from any backend
        std::this_thread::sleep_for(std::chrono::seconds(4));

        std::cout << "Running cluster tests against frontend on port " << frontend_port
                  << std::endl;

        bool ok = test_connections_are_reused(frontend_port);

        ok = wait_for_all_backends(frontend_port) && ok;
        ok = test_api_catalog(frontend_port) && ok;

        ok = test_close_delimited_response_is_not_cached(frontend_port) && ok;

        ok = test_small_response_is_not_delayed(frontend_port) && ok;

        ok = test_chunked_response_survives_the_proxy(frontend_port, backends[0].second) && ok;

        ok = test_paused_backend_is_drained_and_restored(frontend_port, backends[0].second) && ok;

        ok = wait_for_all_backends(frontend_port) && ok;
        ok = test_stalled_backend_is_timed_out(frontend_port, backends[0].first) && ok;

        // Everything below kills a backend for good, so it goes last. Both have to
        // be back first: retiring the only remaining backend makes sputnik take
        // the frontend down with it.
        ok = wait_for_all_backends(frontend_port) && ok;
        ok = test_dead_backend_is_answered_not_dropped(frontend_port, backends[1].first) && ok;

        // backends[1] was killed by the test itself and already reaped
        backends.pop_back();

        const bool frontend_ok =
            terminate_and_wait_process("Frontend", frontend_pid, frontend_port);
        const bool backends_ok = stop_backends_checked(backends);

        if (!frontend_ok)
        {
            std::cout << "FAIL: Frontend terminated abnormally" << std::endl;
        }
        if (!backends_ok)
        {
            std::cout << "FAIL: One or more backends terminated abnormally" << std::endl;
        }

        ok = ok && frontend_ok && backends_ok;
        std::cout << (ok ? "Cluster tests passed" : "Cluster tests FAILED") << std::endl;
        return ok ? 0 : 1;
    }
    catch (...)
    {
        std::cout << Fmi::Exception::Trace(BCP, "An error occurred during test execution")
                  << std::endl;
        try
        {
            std::cout << "Failed: cleaning up processes..." << std::endl;
            if (frontend_pid > 1)
            {
                (void)terminate_and_wait_process("Frontend", frontend_pid, frontend_port);
            }
            (void)stop_backends_checked(backends);
        }
        catch (const std::exception& e)
        {
            std::cerr << e.what() << '\n';
        }
        return 1;
    }
}
