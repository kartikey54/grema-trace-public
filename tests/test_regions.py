from grema_trace.regions import find_regions, geo_label, geo_satisfies, region_geo


def test_aws_regions():
    found = find_regions('  region = "ca-central-1"', "terraform")
    assert [(r.region, r.family, r.geo) for r in found] == [("ca-central-1", "aws", "CA")]
    assert region_geo("us-east-1") == ("aws", "US")
    assert region_geo("eu-central-1") == ("aws", "DE")
    assert region_geo("us-gov-west-1") == ("aws", "US")


def test_aws_region_inside_hostname():
    found = find_regions("image: 1234.dkr.ecr.ca-central-1.amazonaws.com/api:1", "yaml")
    assert [r.region for r in found] == ["ca-central-1"]


def test_gcp_regions():
    assert region_geo("northamerica-northeast1") == ("gcp", "CA")
    assert region_geo("us-central1") == ("gcp", "US")
    found = find_regions('location = "northamerica-northeast2"', "terraform")
    assert [r.geo for r in found] == ["CA"]


def test_azure_only_with_location_key():
    assert [r.region for r in find_regions('location = "canadacentral"', "terraform")] == ["canadacentral"]
    assert find_regions("eastus is a word here", "python") == []
    assert [r.geo for r in find_regions("  location: eastus2", "yaml")] == ["US"]


def test_no_false_positive_on_similar_strings():
    assert find_regions("us-east-one", "yaml") == []
    assert find_regions("focus-east-1x", "yaml") == []


def test_geo_satisfies():
    assert geo_satisfies("CA", "CA")
    assert not geo_satisfies("US", "CA")
    assert geo_satisfies("DE", "EU")
    assert geo_satisfies("EU", "EU")
    assert not geo_satisfies("CH", "EU")
    assert geo_satisfies("ca", "CA")


def test_geo_label():
    assert geo_label("CA") == "Canada"
    assert geo_label("US") == "United States"
    assert geo_label("ZZ") == "ZZ"
