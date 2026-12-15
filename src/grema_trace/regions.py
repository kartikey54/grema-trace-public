"""Cloud region strings and the country (geo) they sit in."""

from __future__ import annotations

import re
from dataclasses import dataclass

_DIRS = "north|south|east|west|central|northeast|southeast|northwest|southwest"
AWS_RE = re.compile(rf"(?<![A-Za-z0-9])((?:us|ca|eu|ap|sa|me|af|il|mx)(?:-gov)?-(?:{_DIRS})-\d)(?![A-Za-z0-9])")
GCP_RE = re.compile(
    rf"(?<![A-Za-z0-9-])((?:northamerica|southamerica|europe|asia|australia|me|africa|us)-(?:{_DIRS})\d{{1,2}})"
    r"(?![A-Za-z0-9])"
)
AZURE_LOC_RE = re.compile(r"""\blocation["']?\s*[:=]\s*["']?([a-z0-9]+)["']?""", re.IGNORECASE)

AWS_GEO = {
    "ca-central-1": "CA", "ca-west-1": "CA",
    "eu-west-1": "IE", "eu-west-2": "GB", "eu-west-3": "FR", "eu-central-1": "DE",
    "eu-central-2": "CH", "eu-north-1": "SE", "eu-south-1": "IT", "eu-south-2": "ES",
    "ap-south-1": "IN", "ap-south-2": "IN", "ap-southeast-1": "SG", "ap-southeast-2": "AU",
    "ap-southeast-3": "ID", "ap-southeast-4": "AU", "ap-southeast-5": "MY", "ap-southeast-7": "TH",
    "ap-southeast-6": "NZ", "ap-east-2": "TW",
    "ap-northeast-1": "JP", "ap-northeast-2": "KR", "ap-northeast-3": "JP", "ap-east-1": "HK",
    "sa-east-1": "BR", "me-south-1": "BH", "me-central-1": "AE", "af-south-1": "ZA",
    "il-central-1": "IL", "mx-central-1": "MX",
}
GCP_GEO = {
    "northamerica-northeast1": "CA", "northamerica-northeast2": "CA", "northamerica-south1": "MX",
    "southamerica-east1": "BR", "southamerica-west1": "CL",
    "europe-west1": "BE", "europe-west2": "GB", "europe-west3": "DE", "europe-west4": "NL",
    "europe-west6": "CH", "europe-west8": "IT", "europe-west9": "FR", "europe-west10": "DE",
    "europe-west12": "IT", "europe-north1": "FI", "europe-north2": "SE", "europe-central2": "PL",
    "europe-southwest1": "ES",
    "asia-east1": "TW", "asia-east2": "HK", "asia-northeast1": "JP", "asia-northeast2": "JP",
    "asia-northeast3": "KR", "asia-south1": "IN", "asia-south2": "IN", "asia-southeast1": "SG",
    "asia-southeast2": "ID", "australia-southeast1": "AU", "australia-southeast2": "AU",
    "me-west1": "IL", "me-central1": "QA", "me-central2": "SA", "africa-south1": "ZA",
}
AZURE_GEO = {
    "canadacentral": "CA", "canadaeast": "CA",
    "eastus": "US", "eastus2": "US", "westus": "US", "westus2": "US", "westus3": "US",
    "centralus": "US", "northcentralus": "US", "southcentralus": "US", "westcentralus": "US",
    "northeurope": "IE", "westeurope": "NL", "uksouth": "GB", "ukwest": "GB",
    "francecentral": "FR", "germanywestcentral": "DE", "swedencentral": "SE",
    "switzerlandnorth": "CH", "norwayeast": "NO", "polandcentral": "PL", "italynorth": "IT",
    "spaincentral": "ES", "australiaeast": "AU", "australiasoutheast": "AU", "japaneast": "JP",
    "japanwest": "JP", "koreacentral": "KR", "southeastasia": "SG", "eastasia": "HK",
    "centralindia": "IN", "brazilsouth": "BR", "uaenorth": "AE", "southafricanorth": "ZA",
}

EU_MEMBERS = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT",
    "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
}

GEO_LABELS = {
    "CA": "Canada", "US": "United States", "EU": "European Union", "GB": "United Kingdom",
    "IE": "Ireland", "DE": "Germany", "FR": "France", "NL": "Netherlands", "SE": "Sweden",
    "CH": "Switzerland", "AU": "Australia", "JP": "Japan", "IN": "India", "SG": "Singapore",
    "BR": "Brazil", "MX": "Mexico", "unknown": "Region unknown",
}


@dataclass(frozen=True)
class RegionHit:
    region: str
    family: str  # aws | gcp | azure
    geo: str     # ISO country code, or "unknown"


def _us_prefix(region: str) -> str:
    return "US" if region.startswith("us-") else "unknown"


def region_geo(region: str) -> tuple[str, str]:
    """Return (family, geo) for a region string."""
    if AWS_RE.fullmatch(region):
        return "aws", AWS_GEO.get(region, _us_prefix(region))
    if GCP_RE.fullmatch(region):
        return "gcp", GCP_GEO.get(region, _us_prefix(region))
    if region in AZURE_GEO:
        return "azure", AZURE_GEO[region]
    return "unknown", "unknown"


def find_regions(line: str, kind: str) -> list[RegionHit]:
    """Region strings on one line. Azure names are only trusted after a location key."""
    out: list[RegionHit] = []
    for m in AWS_RE.finditer(line):
        r = m.group(1)
        out.append(RegionHit(r, "aws", AWS_GEO.get(r, _us_prefix(r))))
    for m in GCP_RE.finditer(line):
        r = m.group(1)
        out.append(RegionHit(r, "gcp", GCP_GEO.get(r, _us_prefix(r))))
    for m in AZURE_LOC_RE.finditer(line):
        r = m.group(1).lower()
        if r in AZURE_GEO:
            out.append(RegionHit(r, "azure", AZURE_GEO[r]))
    return out


def geo_satisfies(geo: str, commitment: str) -> bool:
    geo, commitment = geo.upper(), commitment.upper()
    if commitment == "EU":
        return geo == "EU" or geo in EU_MEMBERS
    return geo == commitment


def geo_label(geo: str) -> str:
    return GEO_LABELS.get(geo, GEO_LABELS.get(geo.upper(), geo))
