# FM Agent Multi-Backend Configuration

This configuration enables FM Agent to use multiple LLM backends simu## Supported P## Supported Providers

| Provider | API Type | Base URL Required | Notes |
|----------|----------|-------------------|-------|
| OpenAI | Native | No | Official OpenAI API |
| DeepSeek | OpenAI-compatible | Yes | DeepSeek API |
| Kimi | OpenAI-compatible | Yes | Moonshot AI |
| Azure OpenAI | Azure | Yes | Azure-hosted OpenAI |
| ModelScope | OpenAI-compatible | Yes | MiniMax, Qwen, and other models |
| Self-hosted | OpenAI-compatible | Yes | Local VLLM, Ollama, etc. |
| Provider | API Type | Base URL Required | Notes |
|----------|----------|-------------------|-------|
| OpenAI | Native | No | Official OpenAI API |
| DeepSeek | OpenAI-compatible | Yes | DeepSeek API |
| Kimi | OpenAI-compatible | Yes | Moonshot AI |
| Azure OpenAI | Azure | Yes | Azure-hosted OpenAI |
| ModelScope | OpenAI-compatible | Yes | MiniMax, Qwen, and other models |
| Self-hosted | OpenAI-compatible | Yes | Local VLLM, Ollama, etc. |y, allowing for hybrid task completion across different models and providers.

## Features

- **Multiple Provider Support**: OpenAI, DeepSeek, Kimi, Azure OpenAI, and self-hosted models
- **Intelligent Model Selection**: Choose models based on task type, load balancing, or round-robin
- **Fallback Mechanisms**: Automatic fallback to alternative models if primary model fails
- **Unified API**: Single interface for all supported LLM providers via LiteLLM

## Quick Start

1. **Set Environment Variables**:
   ```bash
   export OPENAI_API_KEY="your-openai-key"
   export DEEPSEEK_API_KEY="your-deepseek-key"
   export KIMI_API_KEY="your-kimi-key"
   # Add other API keys as needed
   ```

2. **Run the Example**:
   ```bash
   python multi_backend_example.py
   ```

## Configuration Structure

### Model Providers

Define your LLM providers in the `model_providers` section:

```yaml
model_providers:
  openai_official:
    provider: openai
    api_key_env: OPENAI_API_KEY
    base_url: null  # Uses official API

  deepseek:
    provider: deepseek
    api_key_env: DEEPSEEK_API_KEY
    base_url: null

  kimi:
    provider: openai  # Kimi uses OpenAI-compatible API
    api_key_env: KIMI_API_KEY
    base_url: "https://api.moonshot.cn/v1"

  self_hosted:
    provider: openai
    api_key_env: SELF_HOSTED_API_KEY
    base_url: "http://localhost:8000/v1"

  modelscope:
    provider: openai  # ModelScope uses OpenAI-compatible API
    api_key_env: MODELSCOPE_API_KEY
    base_url: "https://api-inference.modelscope.cn/v1"
```

### Models

Configure specific models with their providers:

```yaml
models:
  gpt4:
    model: gpt-4
    model_provider: openai_official
    context_window: 8192
    input_cost_per_token: 0.00003
    output_cost_per_token: 0.00006

  deepseek_chat:
    model: deepseek-chat
    model_provider: deepseek
    context_window: 32768
    input_cost_per_token: 0.0000014
    output_cost_per_token: 0.0000028
```

### Agent Configuration

Set up the agent with multiple models and selection strategy:

```yaml
agents:
  trae_agent:
    model: gpt4  # Primary model
    models:  # List of available models
      - gpt4
      - deepseek_chat
      - kimi_chat
    model_selection_strategy: task_based  # primary, round_robin, load_balance, task_based
```

## Model Selection Strategies

### Primary
Always uses the primary model specified in `model` field.

### Round Robin
Cycles through available models in order for each task.

### Load Balance
Distributes tasks based on model capacity and current load.

### Task Based
Selects models based on task context:
- `coding`: Prefers models good at code generation
- `analysis`: Uses analytical models
- `educational`: Selects explanatory models
- Default: Falls back to primary model

## Supported Providers

| Provider | API Type | Base URL Required | Notes |
|----------|----------|-------------------|-------|
| OpenAI | Native | No | Official OpenAI API |
| DeepSeek | Native | No | DeepSeek API |
| Kimi | OpenAI-compatible | Yes | Moonshot AI |
| Azure OpenAI | Azure | Yes | Azure-hosted OpenAI |
| Self-hosted | OpenAI-compatible | Yes | Local VLLM, Ollama, etc. |

## Environment Variables

Set these environment variables for your API keys:

```bash
# Required for each provider you use
OPENAI_API_KEY=sk-...
DEEPSEEK_API_KEY=sk-...
KIMI_API_KEY=sk-...
AZURE_API_KEY=...
MODELSCOPE_API_KEY=ms-...  # For ModelScope models like MiniMax
SELF_HOSTED_API_KEY=...

# Optional: Azure specific
AZURE_API_BASE=https://your-resource.openai.azure.com/
AZURE_API_VERSION=2023-12-01-preview
```

## Troubleshooting

### Common Issues

1. **API Key Not Set**: Ensure all required environment variables are set
2. **Base URL Issues**: Check that base URLs are correct for self-hosted models
3. **Rate Limits**: Different providers have different rate limits
4. **Model Not Available**: Verify model names match provider documentation

### Testing Configuration

Run the example script with dry-run mode to test configuration without API calls:

```python
agent = MultiBackendAgent(
    name="test-agent",
    models=config.trae_agent.models,
    selection_strategy=config.trae_agent.model_selection_strategy,
    dry_run=True  # No actual API calls
)
```

## Advanced Usage

### Custom Selection Strategy

You can implement custom model selection logic by extending the `MultiBackendAgent` class:

```python
class CustomAgent(MultiBackendAgent):
    def _select_model(self, task: AgentTaskSpec) -> ModelConfig:
        # Your custom logic here
        if "urgent" in task.objective.lower():
            return self.models["gpt4"]
        return super()._select_model(task)
```

### Cost Optimization

Monitor costs by checking the metadata in task results:

```python
result = await agent.run(task)
for candidate in result.candidates:
    cost = candidate.metadata.get("cost", 0)
    model = candidate.metadata.get("selected_model")
    print(f"Cost for {model}: ${cost:.4f}")
```

## Contributing

When adding new providers:

1. Add provider configuration to `model_providers`
2. Define models using that provider
3. Update environment variable documentation
4. Test with the example script

## ModelScope Integration

ModelScope provides access to various open-source models through an OpenAI-compatible API. The system now includes full support for ModelScope models like MiniMax.

**Supported Models**: MiniMax M2, ZhipuAI GLM-4.5, Qwen3 Coder, C4AI Command-R Plus, Qwen3 Next Thinking, Mistral Large Instruct, and other ModelScope models (6/6 tested models working)

**Note**: Not all ModelScope models support API inference. Some models may return connection errors if they don't have API endpoints available.

**Configuration**:
```yaml
model_providers:
  modelscope:
    provider: openai
    api_key: "ms-your-api-key-here"
    base_url: "https://api-inference.modelscope.cn/v1"

models:
  minimax-m2:
    model: "MiniMax/MiniMax-M2"
    model_provider: modelscope
    temperature: 0.7
    max_tokens: 4096
```

**Testing**: Run `python test_minimax.py` to verify MiniMax integration, or use the individual test scripts for each model:
- `python test_zhipuai_glm.py` - ZhipuAI GLM-4.5 ✅
- `python test_qwen3_coder.py` - Qwen3 Coder ✅
- `python test_c4ai_command_r.py` - C4AI Command-R Plus ✅
- `python test_qwen3_next_thinking.py` - Qwen3 Next Thinking ✅
- `python test_mistral_large_instruct.py` - Mistral Large Instruct ✅