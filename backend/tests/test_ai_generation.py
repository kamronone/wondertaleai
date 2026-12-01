import json
import os
from types import SimpleNamespace

import pytest

from ai_generation import GenerateStoryInput, generate_story, validate_generated_story

# Distinct test chapters: a valid provider fixture must not rely on numbering
# identical paragraphs. These samples are synthetic, never provider output.
CHAPTERS = [
    "Amir finds a tiny lantern under the old oak tree and carefully carries it home to show his friends.",
    "The lantern glows softly when the children promise to help a lost bird find its way back to the nest.",
    "At sunrise the friends follow a winding path beside the river and discover a bridge covered in leaves.",
    "They collect the fallen branches together and repair the bridge so the forest animals can cross safely.",
    "A rabbit offers them a basket of berries and explains that the garden gate has been closed by the wind.",
    "Amir notices a little silver key among the flowers and asks the gardener whether it belongs to her.",
    "The gardener opens the gate and invites everyone to plant seeds that will bloom in the coming spring.",
    "The children share their lantern with the shy hedgehog and sit quietly until he feels comfortable nearby.",
    "A gentle rain begins to fall, so the friends build a shelter using leaves and the sticks they collected.",
    "When the clouds disappear, a rainbow leads the children to a hill where an injured butterfly is resting.",
    "They place the butterfly near a warm flower and watch its wings slowly become strong enough to fly.",
    "The butterfly circles a stone fountain, revealing a narrow trail to a meadow filled with golden grass.",
    "In the meadow Amir hears a small bell and helps a shepherd guide three wandering sheep back home.",
    "The grateful shepherd gives each friend a ribbon to remind them of the importance of working together.",
    "As evening approaches, the children notice the lantern becoming dim and decide to return to the village.",
    "They follow the repaired bridge across the river, stopping to see the little bird sleeping in its nest.",
    "Near the garden gate, they water the seeds one final time and thank the gardener for her patient advice.",
    "The villagers welcome them with warm bread and listen as the children explain what they learned that day.",
    "Amir places the lantern on a windowsill where it can shine for any traveler who needs a little guidance.",
    "Before falling asleep, he remembers that kindness is the brightest magic and dreams of another gentle adventure.",
]

def valid_story(language="ru"):
    return json.dumps({
        "title": {"ru":"Амир и волшебная ночь","uz":"Amir va sehrli tun","en":"Amir and the Magical Night"}[language],
        "language":language,
        "pages":CHAPTERS[:8]
    },ensure_ascii=False)

def test_generated_story_validates_eight_pages():
    data=validate_generated_story(valid_story("en"),"en")
    assert len(data.pages)==8
    assert data.language=="en"

@pytest.mark.parametrize("language",["ru","uz","en"])
def test_language_mismatch_is_rejected(language):
    wrong="ru" if language!="ru" else "en"
    with pytest.raises(ValueError):
        validate_generated_story(valid_story(wrong),language)

def test_too_few_pages_rejected():
    payload=json.loads(valid_story())
    payload["pages"]=payload["pages"][:3]
    with pytest.raises(ValueError):
        validate_generated_story(json.dumps(payload),"ru")

def test_ai_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_TEXT_AI",raising=False)
    request=GenerateStoryInput(name="Amir",age=5,language="en",idea="A gentle journey to a hidden garden")
    with pytest.raises(RuntimeError,match="disabled"):
        generate_story(request)

def test_ai_adapter_uses_no_child_photo(monkeypatch):
    monkeypatch.setenv("ENABLE_TEXT_AI","true")
    class FakeResponses:
        def create(self,**kwargs):
            assert "photo" not in kwargs["input"].lower()
            assert kwargs["store"] is False
            return SimpleNamespace(output_text=valid_story("en"))
    fake=SimpleNamespace(responses=FakeResponses())
    request=GenerateStoryInput(name="Amir",age=5,language="en",idea="A gentle journey to a hidden garden")
    assert len(generate_story(request,client=fake).pages)==8


@pytest.mark.parametrize("pages",[8,12,20])
def test_expected_book_lengths(pages):
    payload=json.loads(valid_story("en"))
    payload["pages"]=CHAPTERS[:pages]
    result=validate_generated_story(json.dumps(payload),"en",pages)
    assert len(result.pages)==pages

def test_wrong_page_count_rejected_for_requested_length():
    with pytest.raises(ValueError):
        validate_generated_story(valid_story("en"),"en",12)

def test_multiple_heroes_and_requested_length_in_ai_prompt(monkeypatch):
    monkeypatch.setenv("ENABLE_TEXT_AI","true")
    class FakeResponses:
        def create(self,**kwargs):
            parsed=json.loads(kwargs["input"])
            assert parsed["other_heroes"]==["Aliya","Omar"]
            assert parsed["pages_count"]==12
            assert kwargs["store"] is False
            output=json.loads(valid_story("en"))
            output["pages"]=CHAPTERS[:12]
            return SimpleNamespace(output_text=json.dumps(output))
    client=SimpleNamespace(responses=FakeResponses())
    data=GenerateStoryInput(name="Amir",age=5,language="en",idea="A magical forest journey with friends",other_heroes=["Aliya","Omar"],pages_count=12)
    assert len(generate_story(data,client=client).pages)==12


@pytest.mark.parametrize("field,value",[
    ("name","   "),("idea","            "),("style","  "),
])
def test_blank_ai_request_fields_rejected(field,value):
    from pydantic import ValidationError
    kwargs={"name":"Amir","age":5,"idea":"A magical garden adventure"}
    kwargs[field]=value
    with pytest.raises(ValidationError):
        GenerateStoryInput(**kwargs)


@pytest.mark.parametrize("hero",["   ","x"*46])
def test_invalid_additional_hero_rejected(hero):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        GenerateStoryInput(name="Amir",age=5,idea="A magical garden adventure",other_heroes=[hero])


def test_story_fields_are_trimmed_and_classic_can_be_empty():
    data=GenerateStoryInput(name="  Amir  ",age=5,idea="  A magical garden adventure  ",other_heroes=["  Aliya  "])
    assert data.name=="Amir"
    assert data.idea=="A magical garden adventure"
    assert data.other_heroes==["Aliya"]
    assert data.classic_title==""


def test_whitespace_only_title_rejected():
    payload=json.loads(valid_story("en"))
    payload["title"]="   "
    with pytest.raises(ValueError):
        validate_generated_story(json.dumps(payload),"en")


def test_generated_title_is_trimmed_before_storage():
    payload=json.loads(valid_story("en"))
    payload["title"]="  Amir and the Magical Night  "
    parsed=validate_generated_story(json.dumps(payload),"en")
    assert parsed.title=="Amir and the Magical Night"


@pytest.mark.parametrize("title",["  A  ","  AB  ","   "])
def test_short_generated_title_rejected_after_trimming(title):
    payload=json.loads(valid_story("en"))
    payload["title"]=title
    with pytest.raises(ValueError,match="valid story"):
        validate_generated_story(json.dumps(payload),"en")


@pytest.mark.parametrize("raw",[
    "", "not json", "{}", "[]", '{"title":"Book","language":"en","pages":null}',
    '{"title":"Book","language":"en","pages":["short"]}',
])
def test_malformed_provider_output_is_rejected(raw):
    with pytest.raises(ValueError,match="Model did not return a valid story"):
        validate_generated_story(raw,"en")


def test_provider_markdown_json_fence_is_supported():
    raw="\x60\x60\x60json\n"+valid_story("en")+"\n\x60\x60\x60"
    result=validate_generated_story(raw,"en")
    assert result.language=="en" and len(result.pages)==8


def test_provider_page_with_only_whitespace_is_rejected():
    payload=json.loads(valid_story("en"))
    payload["pages"][0]=" "*100
    with pytest.raises(ValueError,match="Model did not return a valid story"):
        validate_generated_story(json.dumps(payload),"en")


@pytest.mark.parametrize("raw",[None,42,{},["unexpected"]])
def test_non_text_provider_output_is_rejected(raw):
    with pytest.raises(ValueError,match="Model did not return a valid story"):
        validate_generated_story(raw,"en")


def test_full_length_story_rejects_repeated_pages_with_different_whitespace():
    payload=json.loads(valid_story("en"))
    pages=[f"Chapter {index+1}: "+payload["pages"][0] for index in range(20)]
    pages[19]="  "+pages[3].upper()+"  "
    payload["pages"]=pages
    with pytest.raises(ValueError,match="valid story"):
        validate_generated_story(json.dumps(payload),"en",20)

@pytest.mark.parametrize("count",[8,12,20])
def test_repeated_chapter_text_cannot_be_hidden_by_page_labels(count):
    payload=json.loads(valid_story("en"))
    payload["pages"]=[f"Chapter {index+1}: {CHAPTERS[0]}" for index in range(count)]
    with pytest.raises(ValueError,match="valid story"):
        validate_generated_story(json.dumps(payload),"en",count)

def test_duplicate_chapter_in_otherwise_distinct_story_is_rejected():
    payload=json.loads(valid_story("en"))
    payload["pages"][7]="  "+payload["pages"][3].upper()+"  "
    with pytest.raises(ValueError,match="valid story"):
        validate_generated_story(json.dumps(payload),"en")


@pytest.mark.parametrize("raw_suffix", ["\n```\nUnexpected trailing prose", "\n```\n```"])
def test_json_fence_rejects_trailing_material(raw_suffix):
    with pytest.raises(ValueError, match="valid story"):
        validate_generated_story("```json\n"+valid_story("en")+raw_suffix,"en")


def test_provider_extra_properties_are_rejected():
    data=json.loads(valid_story("en"))
    data["unexpected"]="not part of story schema"
    with pytest.raises(ValueError,match="valid story"):
        validate_generated_story(json.dumps(data),"en")


@pytest.mark.parametrize("lang",["ru","uz","en"])
def test_quality_check_accepts_expected_script(lang):
    from ai_generation import validate_story_quality
    pages={
        "ru":["Амир и его друзья отправились в добрый волшебный лес, чтобы помочь маленьким зверятам."]*8,
        "uz":["Amir va uning döstlari sehrli ötmonda mehribon hayvonlarga yordam beriş uçun birga yölga çiqdilar."]*8,
        "en":CHAPTERS[:8],
    }
    # Quality function is independent of structural duplicate checks.
    from ai_generation import GeneratedStory
    validate_story_quality(GeneratedStory(title="Test",language=lang,pages=pages[lang]))


def test_quality_check_rejects_wrong_script_in_one_chapter():
    from ai_generation import validate_story_quality
    data=json.loads(valid_story("en"))
    data["pages"][4]="Амир вместе с друзьями отправился в волшебный лес и помог маленьким птицам найти дорогу домой."
    with pytest.raises(ValueError,match="script"):
        validate_story_quality(validate_generated_story(json.dumps(data),"en"))


@pytest.mark.parametrize("lang,ending",[
    ("en","To be continued!"),("ru","Продолжение следует…"),("uz","Davomi bor."),
])
def test_quality_rejects_explicit_unfinished_ending(lang,ending):
    from ai_generation import GeneratedStory,validate_story_quality
    chapter={
        "en":CHAPTERS[0],
        "ru":"Амир и его друзья отправились в добрый волшебный лес, чтобы помочь маленьким зверятам.",
        "uz":"Amir va uning döstlari sehrli örmonda mehribon hayvonlarga yordam beriş uçun birga yölga çiqdilar.",
    }[lang]
    pages=[chapter]*7+[chapter+" "+ending]
    with pytest.raises(ValueError,match="continuation marker"):
        validate_story_quality(GeneratedStory(title="Test",language=lang,pages=pages))


def test_opt_in_mock_exercises_same_quality_gate(monkeypatch):
    monkeypatch.setenv("ENABLE_TEXT_AI","true")
    monkeypatch.setenv("ENABLE_STORY_OUTPUT_QUALITY_CHECKS","true")
    data=GenerateStoryInput(name="Amir",age=7,language="ru",idea="A friendly forest adventure")
    client=SimpleNamespace(responses=SimpleNamespace(create=lambda **kwargs:SimpleNamespace(output_text=valid_story("ru"))))
    with pytest.raises(ValueError,match="script"):
        generate_story(data,client=client)


@pytest.mark.parametrize("scenario",["success","input_denied","output_denied","incomplete","timeout"])
def test_real_sdk_wire_contract_without_provider_network(monkeypatch,scenario):
    """Use the actual SDK and its JSON deserializer, but only MockTransport.
    Never use a real key, remote endpoint, database or provider billing.
    """
    import httpx
    import openai
    from story_moderation import StoryModerationDenied

    real_openai=openai.OpenAI
    calls=[]
    constructor_calls=[]
    story_text=valid_story("en")

    def handler(request):
        assert request.url.host=="wondertale-provider.invalid"
        assert request.headers["Authorization"]=="Bearer synthetic-test-key"
        body=json.loads(request.content)
        path=request.url.path
        calls.append((path,body))
        if path=="/v1/moderations":
            assert body["model"]=="omni-moderation-latest"
            assert isinstance(body["input"],list)
            flagged=(scenario=="input_denied" and len(calls)==1) or (scenario=="output_denied" and len(calls)==3)
            return httpx.Response(200,json={
                "id":"modr_synthetic","model":"omni-moderation-latest",
                "results":[{"flagged":flagged,"categories":{},"category_scores":{},"category_applied_input_types":{}} for _ in body["input"]]
            })
        assert path=="/v1/responses"
        assert body["model"]=="synthetic-test-model"
        assert body["store"] is False
        assert body["text"]["format"]["strict"] is True
        assert body["text"]["format"]["schema"]["additionalProperties"] is False
        assert body["max_output_tokens"]==5400
        payload=json.loads(body["input"])
        assert set(payload)=={"name","age","other_heroes","classic","idea","style","language","pages_count"}
        assert payload["name"]=="Amir" and payload["pages_count"]==8
        if scenario=="timeout":
            raise httpx.ReadTimeout("synthetic timeout",request=request)
        status="incomplete" if scenario=="incomplete" else "completed"
        return httpx.Response(200,json={
            "id":"resp_synthetic","object":"response","created_at":1700000000,
            "model":"synthetic-test-model","status":status,
            "error":None,"incomplete_details":{"reason":"max_output_tokens"} if status=="incomplete" else None,
            "instructions":None,"metadata":{},"parallel_tool_calls":False,
            "tool_choice":"none","tools":[],"temperature":1,"top_p":1,
            "output":[{"id":"msg_synthetic","type":"message","role":"assistant","status":status,
                       "content":[{"type":"output_text","text":story_text,"annotations":[]}]}]
        })

    def isolated_constructor(**kwargs):
        constructor_calls.append(kwargs)
        assert kwargs["max_retries"]==0
        assert kwargs["timeout"]==95
        return real_openai(api_key="synthetic-test-key",
            base_url="https://wondertale-provider.invalid/v1",
            http_client=httpx.Client(transport=httpx.MockTransport(handler),trust_env=False),
            **kwargs)

    monkeypatch.setattr(openai,"OpenAI",isolated_constructor)
    monkeypatch.setenv("OPENAI_API_KEY","synthetic-test-key")
    monkeypatch.setenv("STORY_TEXT_MODEL","synthetic-test-model")
    monkeypatch.setenv("ENABLE_TEXT_AI","true")
    # The normal constructor path must enforce both checks regardless of flags.
    monkeypatch.setenv("ENABLE_STORY_MODERATION","false")
    monkeypatch.setenv("ENABLE_STORY_OUTPUT_QUALITY_CHECKS","false")
    data=GenerateStoryInput(name="Amir",age=7,language="en",idea="A gentle journey to a hidden garden")
    if scenario=="success":
        result=generate_story(data)
        assert result.pages==CHAPTERS[:8]
    elif scenario in ("input_denied","output_denied"):
        with pytest.raises(StoryModerationDenied):
            generate_story(data)
    elif scenario=="incomplete":
        with pytest.raises(ValueError,match="completed story"):
            generate_story(data)
    else:
        with pytest.raises(openai.APITimeoutError):
            generate_story(data)
    assert len(constructor_calls)==1
    expected={
        "success":["/v1/moderations","/v1/responses","/v1/moderations"],
        "input_denied":["/v1/moderations"],
        "output_denied":["/v1/moderations","/v1/responses","/v1/moderations"],
        "incomplete":["/v1/moderations","/v1/responses"],
        "timeout":["/v1/moderations","/v1/responses"],
    }
    assert [path for path,_ in calls]==expected[scenario]


@pytest.mark.parametrize("old,new",[
    ("Shirin choy, o‘rmon, g‘alaba","Şirin çoy, örmon, ğalaba"),
    ("SH CH Oʻ Gʼ o' g`","Ş Ç Ö Ğ ö ğ"),
    ("Shahnoza va Chingiz chiroqni yoqdi","Shahnoza va Chingiz çiroqni yoqdi"),
    ("Shahnozaning chirog‘i","Şahnozaning çiroği"),
])
def test_generated_uzbek_letter_conversion(old,new):
    from ai_generation import normalize_generated_uzbek
    assert normalize_generated_uzbek(old,["Shahnoza","Chingiz"])==new


def test_uzbek_ai_output_uses_selected_alphabet_without_editing_input(monkeypatch):
    from unittest.mock import Mock
    monkeypatch.setenv("ENABLE_TEXT_AI","true")
    monkeypatch.setenv("ENABLE_STORY_MODERATION","false")
    client=Mock()
    pages=[f"Shahnoza chiroq bilan o‘rmonda do‘stlariga yordam berdi. Ular g‘alaba haqida gaplashdilar. Sahifa {i}." for i in range(1,9)]
    client.responses.create.return_value=SimpleNamespace(output_text=json.dumps({
        "title":"Shahnoza va sehrli chiroq","language":"uz","pages":pages
    },ensure_ascii=False),status="completed",output=None)
    request=GenerateStoryInput(name="Shahnoza",age=7,language="uz",idea="O‘rmonda do‘stlar bilan chiroq topish")
    story=generate_story(request,client=client)
    assert story.title=="Shahnoza va sehrli çiroq"
    assert all("Shahnoza çiroq bilan örmonda döstlariga" in page and "ğalaba" in page for page in story.pages)
    assert json.loads(client.responses.create.call_args.kwargs["input"])["idea"]==request.idea


def test_uzbek_conversion_revalidates_duplicate_pages(monkeypatch):
    from unittest.mock import Mock
    monkeypatch.setenv("ENABLE_TEXT_AI","true")
    monkeypatch.setenv("ENABLE_STORY_MODERATION","false")
    client=Mock()
    first="Amir chiroq topdi va o‘rmonda do‘stlari bilan yangi sarguzashtga tayyorlandi."
    pages=[first,first.replace("ch","ç").replace("o‘","ö").replace("sh","ş")]+CHAPTERS[:6]
    client.responses.create.return_value=SimpleNamespace(output_text=json.dumps({
        "title":"Amir va chiroq","language":"uz","pages":pages
    }),status="completed",output=None)
    with pytest.raises(ValueError,match="valid story"):
        generate_story(GenerateStoryInput(name="Amir",age=7,language="uz",idea="Sehrli o‘rmonda sarguzasht"),client=client)
