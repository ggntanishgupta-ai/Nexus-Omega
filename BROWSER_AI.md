# NEXUS Browser AI

A no-key, no-server chat interface that runs a small open model directly on a compatible device using WebGPU.

## Use
Open the GitHub Pages site for this repository. Tap **Load AI model** once. The first load downloads the model (hundreds of MB) and caches it in the browser. Then chat. Conversation history is stored locally in browser storage.

## Architecture
- Browser UI: `index.html`
- Local inference: `nexus-ai.js` using WebLLM 0.2.87
- Model: Qwen2.5 0.5B Instruct, 4-bit quantised
- No API key, hosted inference server, user account, or paid token service
- No prompt is sent to a NEXUS backend. Model/runtime assets are fetched from public open-source distribution endpoints.

## Limits
This is a small model, not a frontier model. Quality, speed and availability depend on the device GPU, browser WebGPU support, memory and free storage. Some Android devices will not support it. If WebGPU is unavailable or the GPU cannot allocate enough memory, the page reports the failure rather than silently switching to a cloud API. GitHub Pages only hosts the static app; it does not provide inference compute.

## Credits
WebLLM (Apache-2.0) and Qwen2.5 0.5B Instruct (Apache-2.0). See https://github.com/mlc-ai/web-llm and https://huggingface.co/mlc-ai/Qwen2.5-0.5B-Instruct-q4f16_1-MLC.
