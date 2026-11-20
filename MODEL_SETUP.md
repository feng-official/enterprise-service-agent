# 本地完整项目模型说明

目录已集中保存源码与本地模型：

- `models/base/`：Qwen2.5-0.5B-Instruct 基座模型
- `models/lora-v1/`：第一版 LoRA 适配器
- `models/lora-v2/`：迭代版 LoRA 适配器
- `models/deployment-v2/`：部署使用的 v2 适配器与 tokenizer 文件

完整目录不是建议直接上传 GitHub 的版本，模型权重较大。运行真实模型时复制 `.env.example` 为 `.env`，设置：

```dotenv
MODEL_BACKEND=transformers
BASE_MODEL=./models/base
ADAPTER_PATH=./models/deployment-v2
DEVICE=cpu
```

如果使用 `models/lora-v2`，将 `ADAPTER_PATH` 改为 `./models/lora-v2`。

默认演示模式不加载模型。模型文件均来自本机已有项目，未重新下载。
