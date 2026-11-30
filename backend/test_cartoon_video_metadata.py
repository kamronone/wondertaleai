import pytest
from cartoon_video_metadata import validate_video_metadata


def valid():
    return {"streams": [{"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p",
                         "width": 640, "height": 360, "avg_frame_rate": "24/1",
                         "r_frame_rate": "24/1", "duration": "6.0"}],
            "format": {"format_name": "mov,mp4", "duration": "6.0"}}


def test_valid_metadata():
    validate_video_metadata(valid(), 6)


@pytest.mark.parametrize("key,value", [
    ("width", 640.5), ("width", True), ("height", 359), ("width", 1920),
    ("avg_frame_rate", "0/0"), ("avg_frame_rate", "61/1"),
    ("r_frame_rate", "1000000/1"), ("r_frame_rate", "1/2"),
    ("duration", "nan"), ("duration", "7.0"), ("duration", True),
])
def test_invalid_stream(key, value):
    metadata = valid()
    metadata["streams"][0][key] = value
    with pytest.raises(ValueError):
        validate_video_metadata(metadata, 6)


@pytest.mark.parametrize("seconds", [True, 0, 161, float("nan")])
def test_invalid_duration_target(seconds):
    with pytest.raises(ValueError):
        validate_video_metadata(valid(), seconds)


def test_missing_stream_duration():
    metadata = valid()
    del metadata["streams"][0]["duration"]
    with pytest.raises(ValueError):
        validate_video_metadata(metadata, 6)
