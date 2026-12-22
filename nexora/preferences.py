"""Validated single-admin settings; no secrets are accepted or returned."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, StrictBool
from . import store
class Preferences(BaseModel):
    model_config=ConfigDict(extra="forbid")
    inference_mode:Literal["configured","cloud","local","independent"]="configured"
    search_policy:Literal["auto","always","on_request","offline"]="auto"
    require_current:StrictBool=True
    quote_feed:Literal["latest","delayed","realtime"]="latest"
    voice:StrictBool=True
    reveal:Literal["speech","instant"]="speech"
    remember_context:StrictBool=True
    refresh_weather:StrictBool=True
def get():
    raw=store.setting("assistant_preferences",{})
    try:return Preferences.model_validate(raw).model_dump()
    except (ValueError,TypeError):return Preferences().model_dump()
def save(value):
    p=Preferences.model_validate(value).model_dump()
    from . import runtime_mode
    if not runtime_mode.options()[p["inference_mode"]]:raise ValueError("Selected inference mode is not configured on this host.")
    store.set_setting("assistant_preferences",p);return p
