# OCR 桌面识别工具

一个基于 Ollama 的桌面 OCR 识别工具，使用 Python Tkinter 构建的图形界面。

## 功能特性

- 🖼️ **图片支持**：从文件选择或剪贴板粘贴图片
- 📋 **剪贴板集成**：支持 Ctrl+V 直接粘贴截图
- 🤖 **Ollama 集成**：使用本地运行的 Ollama 视觉模型进行 OCR
- 🎨 **简洁界面**：现代化设计，支持深色/浅色主题
- ⚡ **实时识别**：异步处理，不阻塞界面
- 📝 **Markdown 输出**：识别结果支持 Markdown 格式

## 安装依赖

```bash
pip install requests pillow
```

## 使用方法

1. **启动 Ollama 服务**（如果尚未运行）：
   ```bash
   ollama serve
   ```

2. **拉取视觉模型**（例如 deepseek-ocr）：
   ```bash
   ollama pull deepseek-ocr:3b
   ```

3. **运行 OCR 应用**：
   ```bash
   python ocr_app.pyw
   ```

## 使用步骤

1. 启动应用后，可以通过以下方式加载图片：
   - 点击 🖼 按钮选择图片文件
   - 使用 Ctrl+V 粘贴剪贴板中的截图
   - 直接粘贴图片文件路径

2. 在输入框中输入识别提示（可选，默认"识别并输出markdown"）

3. 点击"识别"按钮或按 Enter 键开始识别

4. 识别结果将显示在下方文本区域

## 配置

在 `ocr_app.pyw` 中可以修改以下配置：

```python
MODEL_NAME = "deepseek-ocr:3b"  # 使用的 Ollama 视觉模型
OLLAMA_URL = "http://localhost:11434/api/generate"  # Ollama API 地址
```

## 支持的图片格式

- PNG, JPG/JPEG, BMP, GIF, WebP, TIFF

## 故障排除

### 无法连接 Ollama
- 确认 Ollama 服务已启动：`ollama serve`
- 检查 API 地址是否正确

### 模型不存在
- 使用 `ollama list` 查看已安装的模型
- 使用 `ollama pull <model-name>` 拉取所需模型

### Pillow 未安装
- 运行 `pip install pillow` 安装 Pillow 库

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 开启 Pull Request

## 作者

Leon - [GitHub](https://github.com/leonyvon)

---

⭐ 如果这个项目对你有帮助，请给个 Star！