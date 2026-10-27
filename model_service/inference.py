import torch
from service_config import DEFAULT_MAX_NEW_TOKENS, DEFAULT_TEMPERATURE
from model_loader import get_device
INSTRUCTION = '你是企业智能服务助手。请依据公司制度作答；无依据时不得编造。回答请使用「办理条件 / 所需材料 / 办理流程 / 注意事项」四段格式。'

def build_prompt(tokenizer, message):
    return f'### 指令：\n{INSTRUCTION}\n\n### 输入：\n{message}\n\n### 回答：\n'

def generate_batch(tokenizer, model, messages, max_new_tokens=128, temperature=0.0):
    enc = tokenizer([build_prompt(tokenizer, m) for m in messages], return_tensors='pt', padding=True).to(get_device(model))
    kwargs = dict(max_new_tokens=max_new_tokens, do_sample=temperature > 0, pad_token_id=tokenizer.pad_token_id)
    if temperature > 0:
        kwargs['temperature'] = temperature
    with torch.inference_mode():
        out = model.generate(**enc, **kwargs)
    return tokenizer.batch_decode(out[:, enc['input_ids'].shape[1]:], skip_special_tokens=True)

def generate_answer(tokenizer, model, message, max_new_tokens=DEFAULT_MAX_NEW_TOKENS, temperature=DEFAULT_TEMPERATURE):
    return generate_batch(tokenizer, model, [message], max_new_tokens, temperature)[0].strip()
