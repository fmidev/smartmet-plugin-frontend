%define DIRNAME frontend
%define SPECNAME smartmet-plugin-%{DIRNAME}
Summary: SmartMet frontend plugin
Name: %{SPECNAME}
Version: 26.12.28
Release: 1%{?dist}.fmi
License: MIT
Group: SmartMet/Plugins
URL: https://github.com/fmidev/smartmet-plugin-frontend
Source0: %{name}.tar.gz
BuildRoot: %{_tmppath}/%{name}-%{version}-%{release}-root-%(%{__id_u} -n)

# https://fedoraproject.org/wiki/Changes/Broken_RPATH_will_fail_rpmbuild
%global __brp_check_rpaths %{nil}

%if 0%{?rhel} && 0%{rhel} < 9
%define smartmet_boost boost169
%else
%define smartmet_boost boost
%endif

BuildRequires: rpm-build
BuildRequires: gcc-c++
BuildRequires: make
BuildRequires: %{smartmet_boost}-devel
BuildRequires: smartmet-library-timeseries-devel >= 26.12.3
BuildRequires: smartmet-library-spine-devel >= 26.12.3
BuildRequires: smartmet-library-grid-files-devel >= 26.12.12
BuildRequires: smartmet-engine-sputnik-devel >= 26.12.3
BuildRequires: gdal312-devel
BuildRequires: jsoncpp-devel
BuildRequires: smartmet-library-macgyver-devel >= 26.12.3
BuildRequires: jemalloc
Requires: smartmet-library-macgyver >= 26.12.3
Requires: smartmet-server >= 26.12.3
Requires: smartmet-engine-sputnik >= 26.12.3
Requires: smartmet-library-spine >= 26.12.3
Requires: smartmet-swagger-ui
Requires: smartmet-library-timeseries >= 26.12.3
Requires: smartmet-library-grid-files >= 26.12.12
Requires: jsoncpp
Requires: jemalloc
%if 0%{rhel} >= 7
Requires: %{smartmet_boost}-thread
%endif

%if 0%{rhel} >= 9
BuildRequires: systemd-rpm-macros
Requires(preun): systemd
Requires(post): systemd
Requires(postun): systemd
%endif

#TestRequires: smartmet-library-macgyver-devel >= 26.12.3
#TestRequires: smartmet-library-spine-devel >= 26.12.3
#TestRequires: smartmet-library-spine >= 26.12.3
#TestRequires: smartmet-engine-querydata >= 26.12.3
#TestRequires: smartmet-engine-gis >= 26.12.3
#TestRequires: smartmet-engine-geonames >= 26.12.3-2
#TestRequires: smartmet-engine-observation >= 26.12.3
#TestRequires: smartmet-engine-avi >= 26.12.3
#TestRequires: smartmet-plugin-edr >= 26.12.3
#TestRequires: smartmet-plugin-backend >= 26.12.3
#TestRequires: smartmet-plugin-frontend >= 26.12.3
#TestRequires: smartmet-test-data
#TestRequires: smartmet-test-db
#TestRequires: %{smartmet_boost}-devel
#TestRequires: libconfig17-devel >= 1.7.3
#TestRequires: libconfig17 >= 1.7.3
#TestRequires: dtl
#TestRequires: make
#TestRequires: iproute
#TestRequires: jsoncpp-devel

Provides: %{SPECNAME}
Obsoletes: smartmet-brainstorm-frontend < 16.11.1
Obsoletes: smartmet-brainstorm-frontend-debuginfo < 16.11.1

%description
SmartMet frontend plugin

%prep
rm -rf $RPM_BUILD_ROOT

%setup -q -n %{SPECNAME}

%build -q -n %{SPECNAME}
make %{_smp_mflags}

%install
%makeinstall

%clean
rm -rf $RPM_BUILD_ROOT

%files
%defattr(0775,root,root,0775)
%{_datadir}/smartmet/plugins/%{DIRNAME}.so
%defattr(0644,root,root,0755)
%config(noreplace) %{_sysconfdir}/smartmet/smartmet-frontend.env
%{_sysconfdir}/smartmet/smartmet-frontend.defaults.env
%{_unitdir}/smartmet-frontend.service
%dir %{_datadir}/smartmet/config-schema
%{_datadir}/smartmet/config-schema/plugins.frontend.json


%changelog
* Mon Dec 28 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.28-1.fmi
- Fixed a deadlock when aborting gateway streams during shutdown
- Responses from the cache have the Link, Content-Disposition and Content-Language headers of the backend

* Sat Dec 26 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.26-1.fmi
- Use a random number generator per thread when choosing the backend for an info request
- Do not include the address of the backend in the error response of an info request

* Sat Dec 12 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.12-1.fmi
- Rebuilt against grid-files 26.12.12 (ABI change)

* Fri Dec 11 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.11-1.fmi
- Removed redundant destructor declarations

* Tue Dec  8 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.12.8-1.fmi
- Repackage

* Fri Dec 04 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.4-2.fmi
- Added a schema of the configuration settings, installed as /usr/share/smartmet/config-schema/plugins.frontend.json

* Fri Dec 4 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.4-1.fmi
- Repackaged due to grid-files ABI changes

* Thu Dec 3 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.3-2.fmi
- Do not cache responses whose body ends only when the backend closes the connection

* Thu Dec 3 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.3-1.fmi
- Repackaged due to the ABI change of the date library in macgyver

* Wed Dec 2 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.12.2-1.fmi
- Fixed the summary of backend info when the backends have different records
- Grid parameter info records pass a filter without parameters

* Fri Nov 13 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.11.13-1.fmi
- Include cleanup: files include what they use, unnecessary includes removed. No functional changes

* Wed Nov 11 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.11.11-1.fmi
- Fixed typos in messages and comments

* Sat Nov 7 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.11.7-1.fmi
- Time out clients that stop reading responses (backend.client_stall_timeout)
- qengine and gridgenerations admin requests are now private

* Fri Nov 6 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.11.6-1.fmi
- Include the headers used directly instead of relying on transitive includes
- Rebuilt against the new spine Reactor layout

* Thu Nov 5 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.11.5-1.fmi
- Register the fallback /admin handler as private when admin.uri is empty

* Wed Nov  4 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.11.4-1.fmi
- Repackaged due to a broken debuginfo build

* Sun Oct 25 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.25-1.fmi
- Rebuilt for the smartmet-library-spine 26.10.25-3 catalog changes (private data explorer)

* Mon Oct 19 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.19-1.fmi
- Rebuilt for the smartmet-library-spine 26.10.19-2 catalog changes (basemap sources)

* Sat Oct 17 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.17-1.fmi
- Serve the data explorer at /api/explorer
- Rebuilt for the smartmet-library-spine 26.10.17-1 catalog changes (explorer_defaults)
- Serve the API catalog of the cluster at /api, /.well-known/api-catalog and /api/docs:
  the catalogs of the backends are merged and cached for a minute (api_catalog settings of
  the server configuration)
- Split functions with a cognitive complexity above 25 into smaller helpers, no functional changes

* Fri Oct 16 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.16-2.fmi
- Copy assignments that are implicitly deleted are declared deleted instead of defaulted

* Fri Oct 16 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.16-1.fmi
- Fixed compiler warnings and clang-tidy findings (unused code, unreachable code, empty statements, member initialization, parameter passing, noexcept), no functional changes

* Thu Oct 15 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.15-1.fmi
- Declare member functions and parameters const where nothing is modified (const correctness), no functional changes
- Requires 26.10.15 versions of spine, grid-files due to their ABI changes
- Fixed mechanical clang-tidy findings (internal linkage, unused parameters, initialization, redundant code), no functional changes
- Fixed clang-tidy style findings (loops, nested conditionals, dead code)
- Fixed clang-tidy correctness findings (member initialization, rule of five, printf formats, dead stores)

* Sun Oct 11 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.11-1.fmi
- Report a failure to disable Nagle's algorithm on backend connections and ignore socket close errors explicitly
- Use = default and using declarations where clang-tidy suggests it, no functional changes
- Use emplace and C++ standard library headers where clang-tidy suggests it, no functional changes

* Sat Oct 03 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.3-1.fmi
- Stop timeout longer than the server's shutdown deadline
- Move formatted info responses into the HTTP response

* Fri Oct 02 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.10.2-1.fmi
- Rebuilt against macgyver 26.10.2 where Fmi::Cache::Cache uses CLOCK eviction instead of LRU.
  CLOCK is faster than LRU since a cache hit only takes a shared lock (ABI change)

* Tue Sep 29 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.29-1.fmi
- Cache lookups now negotiate the content encoding with the same rules and the
  same list of codings as the backend that produced the cached variant, using
  Spine::HTTP::rankContentEncodings(). The plugin's own negotiation ignored
  quality values and could not have found the variant a backend chose for a
  request refusing a coding
- The entity-tag of a served variant now names its content encoding, while the
  cache stays keyed by the coding independent entity-tag the backend's ETag
  probe reports
- A cache lookup now tries every content encoding the client accepts, in the
  order it prefers them, before falling back to the unencoded variant. Insisting
  on the single best encoding would miss on every request against a backend whose
  'compresscodings' setting no longer offers it
- A 304 Not Modified answered from the cache names the variant the client
  revalidated in its ETag

* Sat Sep 26 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.26-2.fmi
- Repackaged due to grid-files ABI changes
- Require the 26.9.26 releases of the SmartMet dependencies

* Sat Sep 26 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.26-1.fmi
- Security: forward the client IP resolved by the server in X-Forwarded-For instead of passing
  on the client-supplied header, which let clients choose the IP the backends see

* Wed Sep 23 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.13-3.fmi
- Repackaged due to base library ABI changes
* Fri Sep 18 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.18-3.fmi
- Rebuilt against smartmet-engine-sputnik 26.9.18, whose Engine layout changed

* Fri Sep 18 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.18-2.fmi
- Pause deadlines are now reported in a readable form ('2026-Sep-18 06:18:00 UTC')
  instead of a bare ISO timestamp

* Fri Sep 18 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.9.18-1.fmi
- The pause state is now a single atomic instead of a mutex, a boolean and an
  optional deadline. Testing whether the frontend is paused no longer serializes
  the requests against each other, which the upgrade lock used to do
- Fixed 'continue' with a 'time' parameter: it paused until the given deadline
  and then immediately continued anyway

* Wed Sep 16 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> 26.9.16-1.fmi
- Repackaged due to Fmi::Cache::Cache locking changes

* Thu Sep  3 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.9.3-1.fmi
- Repackage

* Sat Aug 29 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.8.29-1.fmi
- A backend protocol violation (garbled head, malformed chunk framing, unsendable
  request) now closes the backend socket and cancels the timeout timer instead of
  pinning the streamer's buffers and descriptor until backend.timeout
- A timeout firing that raced the buffer-full pause no longer resurrects a stale
  deadline and fails a healthy transfer to a slow client
- Interim 1xx responses buffered together with the final response are discarded
  by re-parsing instead of waiting for a read that may never come
- Drop the dead Connection: close on the cache-hit path
- Require smartmet-server >= 26.8.29: restores the TCP_NODELAY floor a merge
  regressed to 26.8.17, and picks up the server-side fix that closes the client
  connection when a chunked proxied response is truncated mid-body

* Wed Aug 19 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.8.19-1.fmi
- The response_cache sizes are now read with Spine::lookupSizeSetting(), so
  memory_bytes and filesystem_bytes accept readable values such as "32G" or "512MB"
  in addition to plain integers

* Mon Aug 17 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.8.17-1.fmi
- Add HTTP 1.1 keep-alive support

* Tue Jul 28 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.7.28-1.fmi
- Workaround crashes at frontend shutdown

* Tue Jul 14 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> 26.7.14-1.fmi
- Merged the separate compressed and uncompressed response caches into a single
  response cache keyed by (ETag, content encoding). The 'compressed_cache' and
  'uncompressed_cache' settings are deprecated; if no 'response_cache' block is
  given their sizes are summed. This removes the gzip-specific cache dependency
  and allows caching any content encoding.
- Negotiate zstd in addition to gzip (preferring zstd) so zstd responses from
  backends are cached and served correctly.

* Wed Jul  8 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.7.8-1.fmi
- Improve If-None-Match support and add If-Match support

* Fri Jun 26 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> 26.6.26-1.fmi
- Thread naming: Named the backend IO service threads

* Wed Jun 24 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.6.24-1.fmi
- Mass rebuild

* Mon Jun 15 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.6.15-1.fmi
- Repackaged due to ABI changes

* Mon Jun  8 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.6.8-1.fmi
- Repackaged since Sputnik load balancer API changed

* Wed May 27 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.5.27-1.fmi
- Repackaged since Sputnik load balancer API changed

* Mon May 11 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.5.11-1.fmi
- Fix startup race that crashed requestHandler with null itsProxy

* Fri Apr 17 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.4.17-1.fmi
- Repackaged due to API changes

* Mon Apr 13 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> 26.4.13-1.fmi
- Repackaged due to API changes

* Wed Mar 18 2026 Mika Heiskanen <mika.heiskanen@fmi.fi> - 26.3.18-1.fmi
- Improved failure handling (https://jira.fmi.fi/browse/BRAINSTORM-2998)

* Fri Mar 13 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.3.13-4.fmi
- Replace non standard HTTP statuscodes with standard ones

* Wed Mar 11 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.3.11-1.fmi
- Add frontend test support

* Wed Feb  4 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.2.4-1.fmi
- Update to proj-9.7, gdal-3.12, fmt-12

* Mon Jan 12 2026 Andris Pavēnis <andris.pavenis@fmi.fi> 26.1.12-1.fmi
- info?what=qengine: begin column names with capital letter

* Wed Dec 17 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.12.17-1.fmi
- Reimplement backend info summary requests (qengine, gridgenerations, gridgenerationsqd)

* Thu Nov 20 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.11.20-1.fmi
- Fix response of request /info?what=qengine

* Tue Nov 18 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.11.18-1.fmi
- Support logging frontend requests

* Thu Nov 13 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.11.13-1.fmi
- /info?what=qengine: separate list items with ", "

* Mon Nov 10 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.11.10-1.fmi
- Update handling of info request 'qengine'

* Mon Oct 27 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.10.27-1.fmi
- Update due to smartmet-library-spine ABI changes

* Tue Sep  9 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.9.9-1.fmi
- Set CAP_NET_BIND_SERVICE for smartmet-frontend.service
- Specify libjemmaloc.so in LD_PRELOAD (can be overriden in /etc/smartmet/smartmet-frontend.env)

* Mon Sep  1 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.9.1-1.fmi
- Update according to smartmet-library-spine ABI changes

* Wed Aug 20 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.8.20-1.fmi
- smartmet-frontend.service: add setting coredump filter (with override possibility)

* Tue Feb 18 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.2.18-1.fmi
- Update to gdal-3.10, geos-3.13 and proj-9.5

* Fri Jan 17 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.1.17-1.fmi
- Hide internal information from /info responses

* Tue Jan 14 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.1.14-1.fmi
- Remove admin request list:frontend

* Fri Jan 10 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.1.10-1.fmi
- Admin/info request update

* Tue Jan  7 2025 Andris Pavēnis <andris.pavenis@fmi.fi> 25.1.7-1.fmi
- Fix remoutely exploitable HTTP/HTTPS authentication header parsing bug
  (was vulnerable only when admin requests are handled by the frontend plugin directly)

* Wed Nov 13 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.11.13-1.fmi
- Handle admin requests through SmartMet::Spine::ContentHandlerView

* Fri Nov  8 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.11.8-1.fmi
- Repackage due to smartmet-library-spine ABI changes

* Wed Oct 16 2024 Mika Heiskanen <mika.heiskanen@fmi.fi> - 24.10.16-1.fmi
- Repackaged due to ABI changes in grid libraries

* Tue Sep  3 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.9.3-1.fmi
- Repackage due smartmlibrary-grid-files changes

* Wed Aug  7 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.8.7-1.fmi
- Update to gdal-3.8, geos-3.12, proj-94 and fmt-11

* Tue Jul 30 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.7.30-2.fmi
- Fix use of std::enable_shared_from_this (iteraatio 2) and avoid boost::enable_shared_from_this

* Tue Jul 30 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.7.30-1.fmi
- Fix use of std::enable_shared_from_this

* Fri Jul 12 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.7.12-1.fmi
- Replace many boost library types with C++ standard library ones

* Wed Jun 26 2024 Mika Heiskanen <mika.heiskanen@fmi.fi> - 24.6.26-1.fmi
- Return "304 Not Modified" if backends do not respond and If-None-Match or If-Modified-Since was requested

* Thu May 16 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.5.16-1.fmi
- Clean up boost date-time uses

* Tue May  7 2024 Andris Pavēnis <andris.pavenis@fmi.fi> 24.5.7-1.fmi
- Use Date library (https://github.com/HowardHinnant/date) instead of boost date_time

* Mon Feb 26 2024 Mika Heiskanen <mheiskan@rhel8.dev.fmi.fi> - 24.2.26-1.fmi
- Port is now configurable via the systemd env file, default port is 80

* Fri Feb 23 2024 Mika Heiskanen <mika.heiskanen@fmi.fi> 24.2.23-1.fmi
- Full repackaging

* Thu Feb 22 2024 Mika Heiskanen <mika.heiskanen@fmi.fi> - 24.2.20-1.fmi
- Added dummy isAdminQuery method

* Mon Jan 29 2024 Mika Heiskanen <mheiskan@rhel8.dev.fmi.fi> - 24.1.29-1.fmi
- Added systemd files

* Tue Dec  5 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.12.5-1.fmi
- Repackaged due to an ABI change in SmartMetPlugin

* Thu Aug 31 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.8.31-1.fmi
- Cache sizes in bytes can now be defined with strings such as "10G"

* Fri Jul 28 2023 Andris Pavēnis <andris.pavenis@fmi.fi> 23.7.28-1.fmi
- Repackage due to bulk ABI changes in macgyver/newbase/spine

* Tue Jul 11 2023 Andris Pavēnis <andris.pavenis@fmi.fi> 23.7.11-1.fmi
- Use postgresql 15, gdal 3.5, geos 3.11 and proj-9.0

* Mon Jul 10 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.7.10-1.fmi
- Silenced compiler warnings

* Tue Jun 13 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.6.13-1.fmi
- Support internal and environment variables in configuration files

* Mon Mar  6 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.3.6-1.fmi
- Silenced CodeChecker warnings

* Thu Feb 23 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.2.23-2.fmi
- Fixed warning message syntax when retiring a backend

* Thu Feb 23 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.2.23-1.fmi
- Improved handling of retired backends

* Wed Feb 22 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.2.22-1.fmi
- Fixed frontend to remove load balancing counters for a retired backend

* Thu Feb  9 2023 Mika Heiskanen <mika.heiskanen@fmi.fi> - 23.2.9-1.fmi
- Add host name and client IP to stack traces

* Mon Jan 16 2023 Andris Pavenis <andris.pavenis@fmi.fi> 23.1.16-1.fmi
- Support timeout when sending queries to backends

* Mon Nov 28 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.11.28-1.fmi
- Silenced compiler warnings

* Fri Nov 25 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.11.25-1.fmi
- Determine X-Forwarder-Proto header automatically if not provided by a load balancer

* Fri Nov 18 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.11.18-1.fmi
- Try to avoid overlapping error messages by using fmt::format

* Tue Nov  8 2022 Andris Pavenis <andris.pavenis@fmi.fi> 22.11.8-2.fmi
- [BRAINSTORM-2445] Hot-fix to support URLs in format /backend_name/... (iteration 2)

* Tue Nov  8 2022 Andris Pavēnis <andris.pavenis@fmi.fi> 22.11.8-1.fmi
- Handle separately cases when URI prefix is used and is not used

* Tue Oct 25 2022 Andris Pavenis <andris.pavenis@fmi.fi> 22.10.25-1.fmi
- [BRAINSTORM-2445] Hot-fix to support URLs in format /backend_name/...

* Wed Oct  5 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.10.5-1.fmi
- Use modified Sputnik API to get client IP to error logs

* Thu Sep 15 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.9.15-2.fmi
- Add ETag to cached responses

* Wed Sep  7 2022 Andris Pavenis <andris.pavenis@fmi.fi> 22.9.7-1.fmi
- Support using URI prefixes (like /edr/...)

* Thu Aug 25 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.8.25-1.fmi
- Use a generic exception handler for configuration file errors

* Wed Jul 27 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.7.27-1.fmi
- Repackaged since macgyver CacheStats ABI changed

* Tue Jun 21 2022 Andris Pavēnis <andris.pavenis@fmi.fi> 22.6.21-1.fmi
- Add support for RHEL9, upgrade libpqxx to 7.7.0 (rhel8+) and fmt to 8.1.1

* Tue May 24 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.5.24-1.fmi
- Repackaged due to NFmiArea ABI changes

* Mon May 23 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.5.23-1.fmi
- Removed unnecessary linkage to newbase

* Mon Mar 21 2022 Andris Pavēnis <andris.pavenis@fmi.fi> 22.3.21-1.fmi
- Update due to changes in smartmet-library-spine and smartnet-library-timeseries

* Thu Mar 10 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.3.10-1.fmi
- Repackaged due to refactored librariy dependencies

* Thu Jan 27 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.1.27-1.fmi
- Added modification time to status requests

* Mon Jan 24 2022 Andris Pavēnis <andris.pavenis@fmi.fi> 22.1.24-1.fmi
- Repackage due to upgrade from PGDG (gdal 4.3 etc)

* Thu Jan 20 2022 Mika Heiskanen <mika.heiskanen@fmi.fi> - 22.1.20-1.fmi
- Added gridgenerations and gridgenerationsqd admin queries

* Mon Sep 13 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.9.13-1.fmi
- Repackaged due to Fmi::Cache statistics fixes

* Tue Aug 31 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.8.31-1.fmi
- Improved cache statistics output

* Mon Aug 30 2021 Anssi Reponen <anssi.reponen@fmi.fi> - 21.8.30-1.fmi
- Cache counters added (BRAINSTORM-1005)

* Tue Aug 17 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.8.17-1.fmi
- Use the new shutdown API

* Thu Apr 22 2021 Anssi Reponen <anssi.reponen@fmi.fi> - 21.4.22-4.fmi
- Added what=list query (BRAINSTORM-2030)

* Tue Apr 20 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.4.20-4.fmi
- Improved backend request counting

* Tue Apr 20 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.4.20-1.fmi
- Fixed backend request counters not to leak on errors

* Thu Feb 25 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.2.25-1.fmi
- Use a much smaller response cache, it was severely oversized

* Thu Jan 14 2021 Mika Heiskanen <mika.heiskanen@fmi.fi> - 21.1.14-1.fmi
- Repackaged smartmet to resolve debuginfo issues

* Mon Dec  7 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.12.7-1.fmi
- Minor fixes to silence CodeChecker warnings

* Wed Oct 14 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.10.14-1.fmi
- Use new TableFormatter API

* Mon Oct 12 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.10.12-1.fmi
- Prefer lambdas over boost::bind

* Tue Oct  6 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.10.6-1.fmi
- Enable sensible relative libconfig include paths

* Wed Sep 23 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.9.23k8.21-1.fmi
- Use Fmi::Exception instead of Spine::Exception

* Fri Aug 21 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.8.21-1.fmi
- Upgrade to fmt 6.2

* Sat Apr 18 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.4.18-1.fmi
- Upgraded to Boost 1.69

* Tue Mar  3 2020 Mika Heiskanen <mika.heiskanen@fmi.fi> - 20.3.3-1.fmi
- Scan all backends for querydata content without knowing if the admin plugin is installed or not

* Fri Dec 27 2019 Mika Heiskanen <mika.heiskanen@fmi.fi> - 19.12.27-2.fmi
- Added timeformat setting for qengine status queries

* Fri Dec 27 2019 Mika Heiskanen <mika.heiskanen@fmi.fi> - 19.12.27-1.fmi
- Admin qengine status request can now be limited to a particular producer

* Wed Nov 20 2019 Mika Heiskanen <mika.heiskanen@fmi.fi> - 19.11.20-1.fmi
- Repackaged since Spine::Parameter size changed

* Thu Sep 26 2019 Mika Heiskanen <mika.heiskanen@fmi.fi> - 19.9.26-1.fmi
- Repackaged due to ABI changes

* Thu Feb 28 2019 Mika Heiskanen <mika.heiskanen@fmi.fi> - 19.2.28-2.fmi
- Fixed frontend to cache Access-Control-Allow-Origin headers

* Thu Feb 28 2019 Mika Heiskanen <mika.heiskanen@fmi.fi> - 19.2.28-1.fmi
- Added client IP to active requests report

* Thu Dec 13 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.12.13-1.fmi
- Added password protection for admin requests
- Added "duration" option for pause/continue requests

* Wed Dec 12 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.12.12-2.fmi
- Implemented pause and continue requests

* Tue Dec  4 2018 Pertti Kinnia <pertti.kinnia@fmi.fi> - 18.12.4-1.fmi
- Repackaged since Spine::Table size changed

* Mon Nov  5 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.11.5-1.fmi
- Improved error handling
- Added tracking of the number of active requests to each backend

* Thu Oct  4 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.10.4-1.fmi
- Filesystem cache directory setting can now be unset if the configured size is zero

* Mon Sep 10 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.9.10-1.fmi
- Silenced last CodeChecker warnings

* Sun Aug 26 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.8.26-1.fmi
- Silenced CodeChecker warnings

* Thu Aug 16 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.8.16-1.fmi
- Code cleanup

* Mon Aug 13 2018 Pertti Kinnia <pertti.kinnia@fmi.fi> - 18.8.13-1.fmi
- Use 'admin' as service name for qengine backend detection; pointforecast -plugin is not necessarily enabled (BS-1268)

* Wed Aug  8 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.8.8-1.fmi
- Silenced more CodeChecker warnings

* Fri Aug  3 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.8.3-1.fmi
- Silenced CodeChecker warnings

* Fri Jul 27 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.7.27-1.fmi
- Faster formatting of response header dates

* Tue Jun 19 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.6.19-1.fmi
- Prevent crashes if common content for some producer is empty

* Mon Jun 11 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.6.11-1.fmi
- Made backend timeout configurable using backend.timeout. Default is 600 seconds
- Made backend thread count configurable using backend.threads. Default is 20.

* Mon May 14 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.5.14-1.fmi
- Added handling of high_load response code 1234

* Wed May  9 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.4.9-1.fmi
- Added an admin query listing active requests

* Sat Apr  7 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.4.7-1.fmi
- Upgrade to boost 1.66

* Wed Mar 21 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.3.21-1.fmi
- SmartMetCache ABI changed

* Tue Mar 20 2018 Mika Heiskanen <mika.heiskanen@fmi.fi> - 18.3.20-1.fmi
- Full recompile of all server plugins

* Fri Dec  1 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.12.1-1.fmi
- Send cache headers also for cached responses as requested by RFC7232

* Fri Nov 24 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.11.24-1.fmi
- Improved cache header handling

* Thu Sep  7 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.9.7-1.fmi
- Add server name to cached responses

* Mon Aug 28 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.8.28-1.fmi
- Upgrade to boost 1.65

* Tue Apr 11 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.4.11-1.fmi
- Enable CORS by allowing Access-Control-Allow-Origin for all hosts

* Sat Apr  8 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.4.8-1.fmi
- Simplified error reporting

* Thu Mar 16 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.3.16-1.fmi
- Switched from json_spirit to jsoncpp

* Wed Mar 15 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.3.15-1.fmi
- Recompiled since Spine::Exception changed

* Wed Jan  4 2017 Mika Heiskanen <mika.heiskanen@fmi.fi> - 17.1.4-1.fmi
- Changed to use renamed SmartMet base libraries

* Wed Nov 30 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.11.30-1.fmi
- No installation for configuration

* Tue Nov  1 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.11.1-1.fmi
- Namespace changed

* Thu Sep 29 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.9.29-1.fmi
- Bug fix: do not let async operations exit by throwing

* Tue Sep  6 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.9.6-1.fmi
- New exception handler
- Fixed configuration file parser error messages to refer to Frontend, not Dali

* Tue Aug 30 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.8.30-1.fmi
- Base class API change
- Use response code 400 instead of 503

* Fri Aug 26 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.8.26-1.fmi
- Resend requests to another backend on shutdown only, not if the backend has crashed

* Tue Aug 23 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.8.23-1.fmi
- The internal HTTP response code for shutdown is now 3210, not 503

* Mon Aug 15 2016 Markku Koskela <markku.koskela@fmi.fi> - 16.8.15-1.fmi
- The init(),shutdown() and requestHandler() methods are now protected methods
- The requestHandler() method is called from the callRequestHandler() method
- If the frontend receives an HTTP message which status is 503 from the backend
- then it tries automatically to forward the request to another backend server.
- There are some modifications related to the management of the backend server
- lists. Now the backend server identification requires also the port number, because
- serveral servers can run in the same computer.

* Tue Jun 14 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.6.14-1.fmi
- Full recompile

* Thu Jun  2 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.6.2-1.fmi
- Full recompile

* Wed Jun  1 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.6.1-1.fmi
- Added graceful shutdown

* Tue May 31 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.5.31-1.fmi
- Fixed a memory leak in generating the response mime type

* Tue May 17 2016 Tuomo Lauri <tuomo.lauri@fmi.fi> - 16.5.17-1.fmi
- Now discouraging proxy caching with appropriate headers

* Tue Jan 26 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.1.26-1.fmi
- spine API changes

* Mon Jan 18 2016 Mika Heiskanen <mika.heiskanen@fmi.fi> - 16.1.18-1.fmi
- newbase API changed, full recompile

* Fri Dec 11 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.12.11-1.fmi
- Fixed socket leak issue when replying with cached responses

* Wed Nov 18 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.11.18-1.fmi
- SmartMetPlugin now receives a const HTTP Request

* Mon Oct 26 2015 Mika Heiskanen <mika.heiskanen@fmi.fi> - 15.10.26-1.fmi
- Added proper debuginfo packaging

* Fri Aug 28 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.8.28-1.fmi
- Rebuilt against the new Spine

* Mon Aug 24 2015 Mika Heiskanen <mika.heiskanen@fmi.fi> - 15.8.24-1.fmi
- Recompiled due to Convenience.h API changes

* Tue Aug 18 2015 Mika Heiskanen <mika.heiskanen@fmi.fi> - 15.8.18-1.fmi
- Recompile forced by brainstorm API changes

* Mon Aug 17 2015 Mika Heiskanen <mika.heiskanen@fmi.fi> - 15.8.17-1.fmi
- Use -fno-omit-frame-pointer to improve perf use 

* Mon Jul 27 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.7.27-1.fmi
- Now setting no_delay to backend socket

* Mon Apr 13 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.4.13-1.fmi
- Fixed race condition in timeout timer

* Thu Apr  9 2015 Mika Heiskanen <mika.heiskanen@fmi.fi> - 15.4.9-1.fmi
- newbase API changed

* Wed Apr  8 2015 Mika Heiskanen <mika.heiskanen@fmi.fi> - 15.4.8-1.fmi
- Using dynamic linking for smartmet libraries

* Thu Mar 26 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.3.26-1.fmi
- Improved Frontend threading model

* Tue Mar 24 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.3.24-2.fmi
- Using shared_from_this to discourage segfaults

* Tue Mar 24 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.3.24-1.fmi
- Added constraint response status == ok to caching

* Mon Mar 23 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.3.23-1.fmi
- Implemented ETag-based backend response caching

* Wed Feb 25 2015 Tuomo Lauri <tuomo.lauri@fmi.fi> - 15.2.25-1.fmi
- Removed a lot of unncecssary cruft from HTTP forwarding
- Incoming requests are now forwarder as-is, instead of rebuilding them from scratch

* Thu Dec 18 2014 Mika Heiskanen <mika.heiskanen@fmi.fi> - 14.12.18-1.fmi
- Recompiled due to spine API changes

* Tue Jul 1 2014 Mikko Visa <mikko.visa@fmi.fi> - 14.7.1-1.fmi
- Recompile because of API changes

* Fri May 16 2014 Mika Heiskanen <mika.heiskanen@fmi.fi> - 14.5.14-1.fmi
- Fixed bug in proxy response status setting

* Wed May 14 2014 Mika Heiskanen <mika.heiskanen@fmi.fi> - 14.5.14-1.fmi
- Use shared macgyver and locus libraries

* Mon Apr 28 2014 Mika Heiskanen <mika.heiskanen@fmi.fi> - 14.4.28-1.fmi
- Full recompile due to large changes in spine etc APIs

* Tue Jan 14 2014 Tuomo Lauri <tuomo.lauri@fmi.fi> - 14.1.14-1.fmi
- Recompile due to changes in Spine

* Tue Nov  5 2013 Mika Heiskanen <mika.heiskanen@fmi.fi> - 13.11.5-1.fmi
- Updated dependency (maybe unnecessarily)
- Frontend now tries to forward requests to another backend if backend connection fails

* Wed Oct  9 2013 Tuomo Lauri <tuomo.lauri@fmi.fi> - 13.10.9-1.fmi
- Now conforming with the new Reactor initialization API
- Built against the new Spine

* Fri Sep 20 2013 Tuomo Lauri    <tuomo.lauri@fmi.fi>    - 13.9.20-1.fmi
- Slight adjustments to reduce reported errors at Frontend

* Wed Sep 18 2013 Tuomo Lauri    <tuomo.lauri@fmi.fi>    - 13.9.18-1.fmi
- Backend calls no longer block the calling threads
- Backend connection timeoutting implemented

* Fri Sep 6  2013 Tuomo Lauri    <tuomo.lauri@fmi.fi>    - 13.9.6-1.fmi
- Recompiled due Spine changes

* Fri Aug 16 2013 Tuomo Lauri    <tuomo.lauri@fmi.fi>    - 13.8.16-1.fmi
- Added explicit reporting when backend is removed due to throttling

* Thu Aug 15 2013 Tuomo Lauri    <tuomo.lauri@fmi.fi>    - 13.8.15-1.fmi
- Proxy now sets the backend to which forwarding was done to the Response object
- HTTP now informs backend sentinels when forwarding requests

* Mon Aug 12 2013 Mika Heiskanen <mika.heiskanen@fmi.fi> - 13.8.12-1.fmi
- Added connection throttling

* Tue Jul 23 2013 Mika Heiskanen <mika.heiskanen@fmi.fi> - 13.7.23-1.fmi
- Recompiled due to thread safety fixes in newbase & macgyver

* Wed Jul  3 2013 mheiskan <mika.heiskanen@fmi.fi> - 13.7.3-1.fmi
- Update to boost 1.54

* Wed May 15 2013 lauri <tuomo.lauri@fmi.fi> - 13.5.15-1.fmi
- Added apikey header forwarding 

* Tue Apr 23 2013 lauri <tuomo.lauri@fmi.fi> - 13.4.23-1.fmi
- Fixed possible race condition in gateway streamer

* Mon Apr 22 2013 mheiskan <mika.heiskanen@fi.fi> - 13.4.22-1.fmi
- Brainstorm API changed

* Fri Apr 12 2013 lauri <tuomo.lauri@fmi.fi>    - 13.4.12-1.fmi
- Rebuild due to changes in Spine

* Tue Apr  9 2013 mheiskan <mika.heiskanen@fmi.fi> - 13.4.9-1.fmi
- Print a readable error message when a system call sets errno

* Thu Apr  4 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.4.4-1.fmi
- Removed gethostbyaddr from Proxy, since Sputnik already provides the required information

* Wed Apr  3 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.4.3-2.fmi
- Added error reporting to Proxy class

* Wed Apr  3 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.4.3-1.fmi
- Added interruption point to frontend backend socket reading function

* Tue Mar 26 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.3.26-1.fmi
- Fixed a bug which caused a possible deadlock in frontend if user aborts the connection

* Fri Mar 22 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.3.22-1.fmi
- Fixed bug in Frontend streaming, streaming now significantly faster
- Extended IP filtering to all registered plugins

* Mon Mar 11 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.3.11-1.fmi
- Added IP filtering to restrict access to admin functionality

* Wed Feb  6 2013 lauri    <tuomo.lauri@fmi.fi>    - 13.2.6-1.fmi
- Added streaming capabilities from the new server
- Built against new Spine and Server

* Wed Nov  7 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.11.7-1.fmi
- Upgrade to boost 1.52
- Upgrade to refactored spine library

* Tue Oct 16 2012 lauri    <tuomo.lauri@fmi.fi>    - 12.10.16-1.el6.fmi
- Added minimum and maximum times to content reporting

* Thu Aug 30 2012 lauri    <tuomo.lauri@fmi.fi>    - 12.8.30-1.el6.fmi
- Added backend QEngine content reporting

* Wed Aug 15 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.8.15-1.el6.fmi
- Mime type fixes
- Removed HTML formatting from formats other than debug

* Thu Aug  9 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.8.9-1.el6.fmi
- Added possibility to request list of backend machines

* Tue Aug  7 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.8.7-2.el6.fmi
- Added wall clock times to cout messages

* Tue Aug 7  2012 lauri    <tuomo.lauri@fmi.fi>    - 12.8.7-1.el6.fmi
- Added support for WWW-authenticate

* Wed Jul 25 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.7.25-1.el6.fmi
- Reimplemented clusterinfo query

* Mon Jul  9 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.7.9-1.el6.fmi
- Fixed to use getSingleton for accessing engines

* Thu Jul  5 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.7.5-2.el6.fmi
- Modified to use improved Sputnik API

* Thu Jul  5 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.7.5-1.el6.fmi
- Upgrade to boost 1.50

* Wed Apr  4 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.4.4-1.el6.fmi
- full recompile due to common lib change

* Mon Apr  2 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.4.2-1.el6.fmi
- macgyver change forced recompile

* Sat Mar 31 2012 mheiskan <mika.heiskanen@fmi.fi> - 12.3.31-1.el5.fmi
- Upgrade to boost 1.49

* Thu Dec 29 2011 mheiskan <mika.heiskanen@fmi.fi> - 11.12.29-1.el5.fmi
- Forward Accept-Encoding and If-Modified-Since headers to backend

* Wed Dec 21 2011 mheiskan <mika.heiskanen@fmi.fi> - 11.12.21-1.el6.fmi
- RHEL6 release

* Tue Aug 16 2011 mheiskan <mika.heiskanen@fmi.fi> - 11.8.16-1.el5.fmi
- Upgrade to boost 1.47

* Thu Mar 24 2011 mheiskan <mika.heiskanen@fmi.fi> - 11.3.24-1.el5.fmi
- Upgrade to boost 1.46

* Thu Oct 28 2010 mheiskan <mika.heiskanen@fmi.fi> - 10.10.28-1.el5.fmi
- Recompiled due to external API changes

* Tue Sep 14 2010 mheiskan <mika.heiskanen@fmi.fi> - 10.9.14-1.el5.fmi
- Upgrade to boost 1.44

* Mon Aug 16 2010 westerba <antti.westerberg@fmi.fi> - 10.8.16-1.el5.fmi
- Changed the plugin name to frontend (this is the plugins real functionality)

* Fri Jan 15 2010 mheiskan <mika.heiskanen@fmi.fi> - 10.1.15-1.el5.fmi
- Upgrade to boost 1.41

* Wed Dec 30 2009 westerba <antti.westerberg@fmi.fi> - 9.12.30-1.el5.fmi
- New header parser implementation and fixed the compilation problems.

* Tue Jul 14 2009 mheiskan <mika.heiskanen@fmi.fi> - 9.7.14-2.el5.fmi
- Upgrade to boost 1.39

* Tue Jul 14 2009 westerba <antti.westerberg@fmi.fi> - 9.7.14-1.el5.fmi
- Improved Backend Server logic with shared_ptr's and graceful failures.

* Thu Jul  2 2009 westerba <antti.westerberg@fmi.fi> - 9.7.2-1.el5.fmi
- Remove the backend host from the service pool if forwarding fails.

* Fri Jun 26 2009 westerba <antti.westerberg@fmi.fi> - 9.6.26-1.el5.fmi
- Passing the X-Forwarded-For header to backends

* Thu Jun 11 2009 westerba <antti.westerberg@fmi.fi> - 9.6.11-1.el5.fmi
- Added the possibility to access a selected backend server

* Mon May 18 2009 westerba <antti.westerberg@fmi.fi> - 9.5.18-1.el5.fmi
- Fixed a critical bug which caused the server to crash if IP was not able to be resolved due to failing name server.

* Thu Feb 5 2009 westerba <antti.westerberg@fmi.fi> - 9.2.5-1.el5.fmi
- Fixed a bug that caused instable proxy operation if backend server crashed

* Fri Dec 12 2008 mheiskan <mika.heiskanen@fmi.fi> - 8.12.12-1.el5.fmi
- Error handling

* Wed Nov 26 2008 westerba <antti.westerberg@fmi.fi> - 8.11.26-1.el5.fmi
- Fixed the bug causing truncation of binary content

* Wed Nov 19 2008 westerba <antti.westerberg@fmi.fi> - 8.11.19-1.el5.fmi
- Compiled against new SmartMet API. Passes backend responses as-is.

* Mon Oct 6 2008 mheiskan <mika.heiskanen@fmi.fi> - 8.10.6-1.el5.fmi
- First release

