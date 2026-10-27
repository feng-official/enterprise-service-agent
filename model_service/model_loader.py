import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed
from peft import PeftModel
from service_config import BASE_MODEL, ADAPTER_PATH, DEVICE, MODEL_VERSION

def load_model():
    set_seed(42)
    torch.set_num_threads(4)
    device = 'cuda' if DEVICE != 'cpu' and torch.cuda.is_available() else 'cpu'
    print('[INFO] Loading tokenizer:', ADAPTER_PATH, flush=True)
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, local_files_only=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = 'left'
    print('[INFO] Loading base:', BASE_MODEL, flush=True)
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL, local_files_only=True, torch_dtype=torch.float16 if device == 'cuda' else torch.float32, attn_implementation='eager').to(device)
    print('[INFO] Loading LoRA:', ADAPTER_PATH, flush=True)
    model = PeftModel.from_pretrained(base, ADAPTER_PATH, local_files_only=True) if ADAPTER_PATH else base
    model.eval()
    print('[OK] Model ready.', MODEL_VERSION, device, flush=True)
    return (tokenizer, model)

def get_device(model):
    return next(model.parameters()).device
