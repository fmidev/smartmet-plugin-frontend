#define BOOST_TEST_MODULE "BackendInfoResponseTest"

#include "../frontend/info/BackendInfoFilter.h"
#include "../frontend/info/BackendInfoRec.h"
#include "../frontend/info/BackendInfoResponse.h"
#include "../frontend/info/GridParametersInfoRec.h"
#include <boost/test/included/unit_test.hpp>
#include <json/json.h>
#include <memory>
#include <string>
#include <vector>

using namespace SmartMet::Plugin::Frontend;

namespace
{
// A minimal record: a producer and an origin time, ordered by the time
class TestRec : public BackendInfoRec
{
 public:
  TestRec(const Json::Value& json, const std::string& timeFormat)
      : BackendInfoRec(json, timeFormat),
        producer(json["producer"].asString()),
        origintime(json["origintime"].asString())
  {
  }

  std::vector<std::string> as_vector(const std::string&) const override
  {
    return {producer, origintime};
  }
  Json::Value as_json(const std::string&) const override
  {
    Json::Value json;
    json["producer"] = producer;
    json["origintime"] = origintime;
    return json;
  }
  bool operator<(const BackendInfoRec& other) const override
  {
    return origintime < dynamic_cast<const TestRec&>(other).origintime;
  }
  std::string get_title() const override { return "test"; }
  const std::vector<std::string> get_names() const override { return {"producer", "origintime"}; }
  const std::string& get_producer() const override { return producer; }
  const std::vector<std::string>& get_parameters() const override { return parameters; }
  bool contains_parameters(const std::vector<std::string>&, bool) const override { return true; }

  std::string producer;
  std::string origintime;
  std::vector<std::string> parameters;
};

std::shared_ptr<BackendInfoResponse> response(const std::vector<std::string>& origintimes)
{
  Json::Value json(Json::arrayValue);
  for (const auto& t : origintimes)
  {
    Json::Value rec;
    rec["producer"] = "pal";
    rec["origintime"] = t;
    json.append(rec);
  }
  auto factory = [](const Json::Value& item, const std::string& timeFormat)
  { return std::shared_ptr<BackendInfoRec>(new TestRec(item, timeFormat)); };

  return std::make_shared<BackendInfoResponse>(json, factory, BackendInfoFilter(), "iso");
}
}  // namespace

// The summary of several backends keeps the records all of them have

BOOST_AUTO_TEST_CASE(common_records_of_backends)
{
  auto a = response({"t1", "t2", "t3"});
  auto b = response({"t1", "t2"});

  BackendInfoResponse merged(std::vector<std::shared_ptr<BackendInfoResponse>>{a, b});

  BOOST_REQUIRE_EQUAL(merged.get_producers().size(), 1U);
  const auto& records = merged.get_records("pal");
  BOOST_REQUIRE_EQUAL(records.size(), 2U);
  // The newest is first
  BOOST_CHECK_EQUAL(records[0]->as_vector("iso")[1], "t2");
  BOOST_CHECK_EQUAL(records[1]->as_vector("iso")[1], "t1");
}

// A grid parameter record passes a filter without parameters

BOOST_AUTO_TEST_CASE(grid_parameters_without_parameter_filter)
{
  Json::Value json;
  json["Producer"] = "ECG";
  json["FmiParameterName"] = "T-K";
  json["FmiParameterId"] = 4;
  json["NewbaseParameterName"] = "Temperature";
  json["NewbaseParameterId"] = 4;
  json["Description"] = "Temperature";
  GridParametersInfoRec rec(json, "iso");

  BOOST_CHECK(BackendInfoFilter()(rec));
  BOOST_CHECK(BackendInfoFilter(std::string("ECG"))(rec));
}
