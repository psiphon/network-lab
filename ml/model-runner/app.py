from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
from transformers import pipeline, AutoTokenizer
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="model-runner")

MODEL_ID = os.getenv("MODEL_ID", "gpt2")
MODEL_PATH = os.getenv("MODEL_PATH")
model_spec = MODEL_PATH if MODEL_PATH else MODEL_ID

tokenizer = AutoTokenizer.from_pretrained(model_spec)
# Initialize pipeline on CPU
generator = pipeline("text-generation", model=model_spec, tokenizer=tokenizer, device=-1)

class GenerateRequest(BaseModel):
    inputs: str
    parameters: Optional[dict] = None

@app.get("/")
def root():
    return {"status": "ok", "model": model_spec}

@app.post("/generate")
def generate(req: GenerateRequest):
    params = req.parameters or {}
    max_new_tokens = params.pop("max_new_tokens", params.pop("max_tokens", 256))

    # Apply chat template if the tokenizer has one (instruction-tuned models like SmolLM3)
    if hasattr(tokenizer, "chat_template") and tokenizer.chat_template:
        messages = [{"role": "user", "content": req.inputs}]
        try:
            prompt = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        except Exception:
            prompt = req.inputs
    else:
        prompt = req.inputs

    try:
        out = generator(prompt, max_new_tokens=max_new_tokens, return_full_text=False, **params)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if isinstance(out, list) and len(out) > 0 and "generated_text" in out[0]:
        return {"generated_text": out[0]["generated_text"].strip()}
    return {"generated_text": str(out)}
