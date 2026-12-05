import json
import pytest
from story_json import decode_story_json, check_story_output_size, MAX_STORY_JSON_BYTES


def story():
    return {"title": "Sehrli ö rmon", "language": "uz", "pages": ["A gentle adventure " + str(i) for i in range(8)]}


def test_valid_multilingual_story():
    value = story()
    assert decode_story_json(json.dumps(value, ensure_ascii=False)) == value
    value["title"] = "Волшебный лес"
    assert decode_story_json(json.dumps(value)) == value


@pytest.mark.parametrize("prefix", ['"title":"duplicate",', '"language":"en",', '"pages":[],'])
def test_duplicate_keys(prefix):
    with pytest.raises(ValueError):
        decode_story_json("{" + prefix + json.dumps(story())[1:])


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def test_nonfinite_constant(constant):
    with pytest.raises(ValueError):
        decode_story_json(json.dumps(story()).replace('"uz"', constant))


def test_raw_byte_limit():
    with pytest.raises(ValueError):
        check_story_output_size("я" * MAX_STORY_JSON_BYTES)
    with pytest.raises(ValueError):
        check_story_output_size(" " * (MAX_STORY_JSON_BYTES + 1))
    with pytest.raises(ValueError):
        check_story_output_size(None)


@pytest.mark.parametrize("bad", ["\\ud800", "\\u0000", "\\u001b"])
def test_invalid_escaped_text(bad):
    with pytest.raises(ValueError):
        decode_story_json(json.dumps(story()).replace('"uz"', '"' + bad + '"'))


def test_recursive_and_wrong_shape():
    with pytest.raises(ValueError):
        decode_story_json("[" * 2000 + "]" * 2000)
    value = story()
    value["pages"][0] = {"text": "chapter"}
    with pytest.raises(ValueError):
        decode_story_json(json.dumps(value))
    value = story()
    value["extra"] = True
    with pytest.raises(ValueError):
        decode_story_json(json.dumps(value))
