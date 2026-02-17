from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
from transformers import pipeline
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="model-runner")

MODEL_ID = os.getenv("MODEL_ID", "gpt2")
MODEL_PATH = os.getenv("MODEL_PATH")
model_spec = MODEL_PATH if MODEL_PATH else MODEL_ID

# Initialize pipeline on CPU
generator = pipeline("text-generation", model=model_spec, device=-1)

class GenerateRequest(BaseModel):
    inputs: str
    parameters: Optional[dict] = None

@app.get("/")
def root():
    return {"status": "ok", "model": model_spec}

@app.post("/generate")
def generate(req: GenerateRequest):
    params = req.parameters or {}
    max_new_tokens = params.pop("max_new_tokens", params.pop("max_tokens", 50))
    try:
        out = generator(req.inputs, max_new_tokens=max_new_tokens, **params)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if isinstance(out, list) and len(out) > 0 and "generated_text" in out[0]:
        gen_text = out[0]["generated_text"]
        # If the model returned the full prompt + completion, strip the prompt prefix
        if isinstance(req.inputs, str) and gen_text.startswith(req.inputs):
            gen_text = gen_text[len(req.inputs):]
        return {"generated_text": gen_text}
    return {"generated_text": str(out)}
