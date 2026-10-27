# 发布到GitHub

建议仓库名：enterprise-service-agent

Description：面向企业服务的轻量Agent，集成RAG、受限业务工具、会话记忆、安全策略和人工接管，支持本地模型与Docker演示。

Topics：python, fastapi, agent, rag, qwen, lora, docker

在GitHub新建空仓库，不预先创建README。然后在本目录执行：

```bash
git init
git add .
git commit -m "Initial release"
git branch -M main
```

把下面占位地址替换为自己的仓库地址后再执行：

```bash
git remote add origin https://github.com/YOUR_USERNAME/enterprise-service-agent.git
git push -u origin main
```

也可解压发布包后在GitHub网页上传项目文件，保留目录结构。runtime、缓存、个人信息、真实日志、权重和本机环境文件不在发布包中。NOTICE保留来源及依赖说明；LICENSE由有权发布者选择。
