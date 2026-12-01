"""Opt-in OpenAI adapter for curated fictional illustrations.

No worker starts here, no photo or arbitrary user prompt is accepted.
Construct only in a separately approved isolated pilot. The caller must
supply an additional independent image review gate before storing media.
"""
import base64
from io import BytesIO
from PIL import Image
from illustration_planning import STYLES, MASCOTS, SCENES, SAFETY
from private_illustration_media import MAX_INPUT_BYTES, MAX_DIMENSION, MAX_PIXELS
from story_moderation import moderate_story_text

MODELS=frozenset(("gpt-image-2.5-flare","gpt-image-2.5-sunburst",
                  "gpt-image-2.6-flare","gpt-image-2.6-sunburst"))
CURATED_PROMPTS=frozenset(
    f"{style}. Depict {character} {scene}. {SAFETY}"
    for style in STYLES.values() for character in MASCOTS for scene in SCENES
)


def _validate_png(payload):
    if not isinstance(payload,bytes) or not 0<len(payload)<=MAX_INPUT_BYTES:
        raise ValueError("Invalid provider image")
    try:
        with Image.open(BytesIO(payload)) as image:
            if image.format!="PNG" or getattr(image,"n_frames",1)!=1:
                raise ValueError("Invalid provider image format")
            w,h=image.size
            if not 64<=w<=MAX_DIMENSION or not 64<=h<=MAX_DIMENSION or w*h>MAX_PIXELS:
                raise ValueError("Invalid provider image dimensions")
            image.verify()
    except Exception:
        raise ValueError("Invalid provider image") from None
    return payload


class OpenAIIllustrationAdapter:
    """Explicitly injected clients only; no automatic startup or retries here."""

    def __init__(self,client,*,model):
        if not isinstance(model,str) or model not in MODELS:
            raise ValueError("Explicit supported illustration model required")
        self.client=client
        self.model=model

    @staticmethod
    def _prompt(prompt):
        if not isinstance(prompt,str) or prompt not in CURATED_PROMPTS:
            raise ValueError("Only curated fictional illustration prompts are permitted")
        return prompt

    def moderate_prompt(self,prompt):
        try:
            moderate_story_text([self._prompt(prompt)],self.client)
            return True
        except Exception:
            return False

    def render(self,prompt):
        prompt=self._prompt(prompt)
        try:
            result=self.client.images.generate(
                model=self.model,prompt=prompt,n=1,size="1024x1024",
                quality="low",output_format="png",moderation="auto",
            )
            items=getattr(result,"data",None)
            if not isinstance(items,(list,tuple)) or len(items)!=1:
                raise ValueError("Unexpected provider output")
            encoded=getattr(items[0],"b64_json",None)
            if not isinstance(encoded,str) or not 0<len(encoded)<=4*((MAX_INPUT_BYTES+2)//3):
                raise ValueError("Unexpected provider output")
            payload=base64.b64decode(encoded,validate=True)
            return _validate_png(payload)
        except Exception:
            raise RuntimeError("Illustration provider output unavailable") from None

    def moderate_image(self,payload):
        try:
            _validate_png(payload)
            encoded=base64.b64encode(payload).decode("ascii")
            response=self.client.moderations.create(
                model="omni-moderation-latest",
                input=[{"type":"image_url","image_url":{"url":"data:image/png;base64,"+encoded}}],
            )
            results=getattr(response,"results",None)
            return (isinstance(results,(list,tuple)) and len(results)==1
                    and getattr(results[0],"flagged",None) is False)
        except Exception:
            return False
