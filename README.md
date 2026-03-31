# 项目说明（Flask 演示后端）

本项目为一个基于 Flask 的演示后端，提供静态页面托管与若干演示型 API（如“加噪处理”“相似度数据”“定制化结果”等）。当前后端不包含真实的深度学习推理，相关接口以固定数据与演示图片进行模拟，便于前端联调与演示。

## 环境要求
- Python 3.8+（建议 3.9/3.10）
- 操作系统：Windows 10/11（其余平台亦可）

## 依赖安装
在项目根目录执行：

```bash
pip install -r requirements.txt
```

依赖列表（精简）：
- Flask
- Flask-CORS
- Werkzeug

## 启动方式（Windows PowerShell）
```bash
cd ".....\flaskProject"
python .\main_app_demo.py
```

启动后访问：
- 首页：`http://127.0.0.1:5000/`

注意：请从项目根目录启动，当前代码部分路径依赖工作目录（`os.getcwd()`）。

## 目录结构（关键项）
- `main_app_demo.py`：Flask 应用主入口与全部路由
- `models.py`：SQLite 数据表初始化与数据访问封装
- `static/初版前端/最新/`：前端静态资源（`home.html`、`main6.20.html`、演示图片、样式与脚本）
- `uploads/`：上传文件目录（若存在；演示模式下默认不落盘）
- `results/`：加噪结果输出目录（运行时自动创建与写入）
- `users.db`：SQLite 数据库文件（运行时生成）

提示：`static/最新/` 不是当前代码使用的静态目录，空置不影响运行。

## 演示模式说明
当前应用处于“演示模式”，即：
- 文件上传接口 `/api/upload`：仅校验类型并返回虚拟 `file_id`，不保存文件
- 加噪处理 `/api/noise/*`：在后台线程里等待固定时长并拷贝演示图至 `results/` 作为结果
- 相似度、定制化接口：返回固定示例数据或演示图片路径

演示相关常量与目录：
- `DEMO_WAIT_TIME`：模拟处理耗时（秒），默认 32s
- `static/初版前端/最新/demo_images`：演示图片目录
- `static/初版前端/最新/images`：页面所用素材图

## 主要路由与接口
- 页面
  - `/` → `static/初版前端/最新/home.html`
  - `/main` → `static/初版前端/最新/main6.20.html`
  - `/usage-guide` → 使用指南静态页
- 静态资源
  - `/images/<path:filename>` → 服务 `static/初版前端/最新/images/` 下的图片
  - `/video/<filename>`、`/test-video` → 演示视频读取（未实现 Range 断点）
- 认证（演示版，使用 `users.db`）
  - `POST /api/auth/register`、`POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/check`
- 配置与健康检查
  - `GET /api/health`、`GET /api/config`、`GET /api/models`
- 文件上传与下载（演示）
  - `POST /api/upload`（仅返回成功，不落盘）
  - `GET /api/download/<file_type>/<filename>`（当文件存在时可下载）
- 加噪流程（演示）
  - `POST /api/noise/start` → 返回 `task_id`
  - `GET /api/noise/result/<task_id>` → 轮询结果状态
  - `GET /api/get_noised_image/<task_id>`、`GET /api/get_noised_image_file/<task_id>` → 获取图片或文件流
  - `GET /api/export/noise/<task_id>` → 以固定名下载结果
- 定制化与相似度（演示）
  - `POST /api/models/blip`、`POST /api/models/ip-adapter`
  - `GET /api/get_customization_results/<task_id>`
  - `GET /api/get_similarity_results/<task_id>/<model_type>`、`GET /api/similarity/<task_id>/<model_type>`

## 常见问题（FAQ）
1) 能否直接运行？
   - 可以。安装依赖并从项目根启动即可。端口占用请改端口或释放 5000。

2) `results/` 或 `uploads/` 可以删除吗？
   - 可以删除目录或清空内容，不影响启动。应用会在运行时自动创建所需目录；但会丢失历史生成文件。

3) `static/最新/demo_images` 是空的，会影响吗？
   - 不会。实际使用目录是 `static/初版前端/最新/demo_images`。

4) 为什么“上传后”下载不到原文件？
   - 演示模式下 `/api/upload` 不落盘（仅返回 `file_id`），若需真实上传保存，请自行扩展该接口逻辑。

5) 视频播放不能拖动？
   - 现有实现未支持 HTTP Range（206），浏览器可能无法拖动进度。可交由 Nginx/静态服务器托管视频或扩展后端以支持 Range。

## 清理与版本控制建议
- 将以下内容加入 `.gitignore`，避免提交大体积/生成物：
  - `results/`
  - `uploads/`
  - `users.db`
  - `backup_*/`

## 安全与部署建议
- 将 `app.secret_key` 改为从环境变量读取（生产环境务必替换）
- 生产环境收紧 CORS 允许域名
- 使用生产 WSGI/ASGI 服务器（如 gunicorn/uvicorn，Windows 可选 waitress）

## 二次开发指引
- 若要将演示接口替换为真实推理：
  - 在对应接口中接入模型推理逻辑（如深度学习框架、模型权重加载）
  - 明确上传保存策略与结果落盘路径
  - 为长耗时推理改造成“任务 + 轮询”或队列/异步架构

---

 ## 测试代码说明与模型部署建议
 
 ### 现有测试代码功能（未部署模型）
 - 当前后端的“模型相关接口”均为演示/模拟实现：
   - 上传接口只校验并返回虚拟 `file_id`，不保存原始文件；
   - 加噪处理在后台线程中 `sleep` 固定时长，然后复制演示图片到 `results/`；
   - 相似度与定制化接口返回固定示例数据或固定演示图片路径；
   - 页面所展示的“BLIP/IP-Adapter 结果图”来自 `static/初版前端/最新/demo_images`，不涉及真实推理。
 - 目的：为前端联调提供稳定的接口契约与数据形态，便于演示与验证交互流程。当前仓库没有加载、推理或管理任何真实模型参数。
 
 ### 将“演示接口”替换为“真实模型推理”的建议步骤
 1) 明确模型与框架
    - 选择并固定推理框架（如 PyTorch + diffusers/transformers，或 ONNX Runtime/TensorRT）。
    - 列出模型资产（权重、配置、分词器/编码器等）及下载/放置路径，避免硬编码绝对路径。
 
 2) 环境与依赖
    - 新增推理所需依赖到 `requirements.txt`（示例：`torch`, `torchvision`, `transformers`, `diffusers`, `opencv-python`, `onnxruntime-gpu` 等，按需增减）。
    - 规划 GPU/CPU 两套执行路径与参数（CUDA 可选项、显存占用、batch size 等）。
 
 3) 模型生命周期管理
    - 在应用启动时或首次请求时加载模型到内存（懒加载）；
    - 将模型实例置于模块级单例/依赖注入容器，避免重复加载；
    - 提供健康检查与“模型就绪”状态（在 `/api/health` 中返回 `model_loaded: true/false`）。
 
 4) 任务架构与异步执行
    - 将长耗时推理改为“创建任务（返回 task_id）→ 前端轮询/回调获取结果”；
    - 采用线程池/进程池或任务队列（Celery/RQ）执行推理，隔离阻塞；
    - 对任务做并发与队列长度限制，避免OOM与阻塞雪崩。
 
 5) 数据落盘与清理
    - 明确上传保存策略（`uploads/`）与结果保存策略（`results/`），统一 URL 与下载接口；
    - 添加定期清理机制或 TTL，防止磁盘膨胀；将生成物目录加入 `.gitignore`。
 
 6) API 设计与契约
    - 保持与当前前端期望的数据结构一致（字段名、图片 URL、进度与状态码）；
    - 为失败场景设计统一错误响应（超时、资源不足、输入不合规等）。
 
 7) 性能与稳定性
    - 热身推理、启用高效内存格式（`channels_last`/半精度 fp16/bf16）；
    - 如需高吞吐，考虑批处理、模型并行或微服务拆分；
    - 使用 Nginx/静态服务托管大文件与视频，后端专注 API。
 
 8) 观测与安全
    - 加入日志与指标（请求耗时、队列长度、GPU 利用率）；
    - 生产环境设置 `SECRET_KEY`、收紧 CORS、限制上传大小与类型；
    - 对外网部署时，考虑身份鉴权与配额限制。
 
 9) 示例迁移（以加噪流程为例）
    - `POST /api/noise/start`：保存上传文件 → 入队 → 返回 `task_id`；
    - 后台工作进程：加载模型 → 推理 → 生成结果图 → 记录到 DB/文件系统；
    - `GET /api/noise/result/<task_id>`：返回 `running/completed/failed` 与进度；
    - `GET /api/get_noised_image_file/<task_id>`：返回推理生成的真实图片流。


