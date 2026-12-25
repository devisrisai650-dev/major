from datetime import datetime,timezone,timedelta
import pytest
from experiments.usgs_continuous import normalize
NOW=datetime(2025,1,1,12,tzinfo=timezone.utc)
def feature(unit="ft^3/s",code="00060"):
    return {"properties":{"parameter_code":code,"unit_of_measure":unit,
        "monitoring_location_id":"USGS-08176500","time_series_id":"series",
        "value":"10","time":(NOW-timedelta(minutes=15)).isoformat()}}
def test_expected_discharge_unit():
    r=normalize(feature(),NOW)
    assert r[4]==pytest.approx(.28316846592)
    assert r[5]=="m3/s"
def test_expected_height_unit():
    r=normalize(feature("ft","00065"),NOW)
    assert r[4]==pytest.approx(3.048) and r[5]=="m"
@pytest.mark.parametrize("unit",[None,"m^3/s","unknown"])
def test_unverified_unit_rejected(unit):
    with pytest.raises(ValueError):normalize(feature(unit),NOW)
