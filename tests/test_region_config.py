"""Tests for region-scoped key construction."""
from liveops.core.region_config import RegionConfig


def test_default_prefix():
    assert RegionConfig().key_prefix == "liveops:default:"


def test_key_construction():
    config = RegionConfig("eu-west")
    assert config.key("audit", "2026-12-05") == "liveops:eu-west:audit:2026-12-05"
    assert config.key() == "liveops:eu-west"


def test_custom_namespace():
    assert RegionConfig("us", namespace="acme").key_prefix == "acme:us:"


def test_empty_region_falls_back_to_default():
    assert RegionConfig("").region_id == "default"
