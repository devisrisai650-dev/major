from datetime import datetime, timedelta, timezone
import pytest
from floodai.receiver_information_value import Measurement, ReceiverEstimate, information_value

T=datetime(2025,1,1,tzinfo=timezone.utc)
NOW=T+timedelta(minutes=15)
OLD=T-timedelta(minutes=30)

def score(value, provenance="measured", last=OLD, available=NOW):
    p=Measurement("gauge",T,available,value,provenance)
    e=ReceiverEstimate("gauge",OLD,T,2.,1.9,2.1)
    return information_value(p,NOW,last,e,value_scale=1.)

def test_unexpected_measurements_have_higher_value():
    quiet=score(2.)
    changed=score(3.)
    assert quiet.eligible and changed.eligible
    assert changed.score>quiet.score
    assert changed.age_gain==quiet.age_gain==.5
    assert changed.innovation==1.
    assert 0<=changed.score<=1

def test_duplicates_and_estimates_do_not_refresh_age():
    assert not score(3.,last=T).eligible
    assert not score(3.,provenance="estimated").eligible

def test_future_availability_rejected():
    with pytest.raises(ValueError):
        score(3.,available=NOW+timedelta(seconds=1))

def test_first_measurement_without_receiver_estimate():
    p=Measurement("gauge",T,NOW,2.)
    result=information_value(p,NOW,None,None,value_scale=1.)
    assert result.eligible and result.age_gain==1.
    assert result.reason=="no_receiver_estimate"

def test_wrong_target_rejected():
    p=Measurement("gauge",T,NOW,2.)
    e=ReceiverEstimate("gauge",OLD,NOW,2.,1.,3.)
    with pytest.raises(ValueError):
        information_value(p,NOW,OLD,e,value_scale=1.)
