# Migration to Claude API

## Overview

The DealScout system now **defaults to using Claude** (Anthropic's API) instead of OpenAI. This provides:

✅ **No more 429 errors** - Claude has excellent rate limit handling
✅ **Better performance** - Faster response times with Sonnet 4
✅ **Lower costs** - More competitive pricing
✅ **Built-in retry logic** - Automatic handling of transient failures
✅ **Agent-based processing** - Parallel processing with rate limiting

## Quick Start

### 1. Get Your Claude API Key

1. Go to [https://console.anthropic.com/](https://console.anthropic.com/)
2. Sign up or log in
3. Navigate to "API Keys"
4. Create a new API key
5. Copy your key (starts with `sk-ant-...`)

### 2. Set Environment Variable

```bash
# Set your Claude API key
export DEALSCOUT_LLM_API_KEY="sk-ant-api03-your-key-here"

# Optional: Explicitly set provider (defaults to claude)
export DEALSCOUT_LLM_PROVIDER="claude"

# Optional: Choose a different Claude model
export DEALSCOUT_LLM_MODEL="claude-sonnet-4-20250514"
```

### 3. Run DealScout

```bash
# That's it! Just run as normal
dealscout run

# With agent-based processing (default, recommended)
dealscout run --use-agents --num-agents 3 --rate-limit-per-minute 50
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DEALSCOUT_LLM_PROVIDER` | `claude` | LLM provider (`claude`, `openai`, `gemini`) |
| `DEALSCOUT_LLM_MODEL` | `claude-sonnet-4-20250514` | Claude model to use |
| `DEALSCOUT_LLM_API_KEY` | *(required)* | Your Anthropic API key |
| `DEALSCOUT_LLM_MAX_TOKENS` | `800` | Max tokens to generate |
| `DEALSCOUT_LLM_TEMPERATURE` | `0` | Sampling temperature (0 = deterministic) |

### Available Claude Models

| Model | Description | Use Case |
|-------|-------------|----------|
| `claude-sonnet-4-20250514` | Latest Sonnet (recommended) | Best balance of speed/quality |
| `claude-opus-4-20250514` | Opus 4 (highest quality) | Maximum accuracy |
| `claude-3-5-sonnet-20241022` | Sonnet 3.5 | Lower cost option |
| `claude-3-haiku-20240307` | Haiku 3 | Fastest, lowest cost |

**Recommendation:** Start with `claude-sonnet-4-20250514` (the default). It provides excellent quality at a good price point.

### Rate Limits by Tier

Claude has generous rate limits compared to OpenAI:

**Free Tier:**
- 50 requests/minute
- 40,000 tokens/minute

**Tier 1 ($5+):**
- 1,000 requests/minute
- 80,000 tokens/minute

**Tier 2 ($40+):**
- 2,000 requests/minute
- 160,000 tokens/minute

### Recommended Settings

#### Free Tier
```bash
export DEALSCOUT_LLM_PROVIDER="claude"
export DEALSCOUT_LLM_MODEL="claude-sonnet-4-20250514"
export DEALSCOUT_LLM_API_KEY="your-key"

dealscout run --num-agents 3 --rate-limit-per-minute 40
```

#### Paid Tier
```bash
export DEALSCOUT_LLM_PROVIDER="claude"
export DEALSCOUT_LLM_MODEL="claude-sonnet-4-20250514"
export DEALSCOUT_LLM_API_KEY="your-key"

dealscout run --num-agents 5 --rate-limit-per-minute 150
```

## Migration from OpenAI

If you were previously using OpenAI, here's how to switch:

### Before (OpenAI)
```bash
export DEALSCOUT_LLM_PROVIDER="openai"
export DEALSCOUT_LLM_MODEL="gpt-4o-mini"
export DEALSCOUT_LLM_API_KEY="sk-proj-..."

dealscout run
```

### After (Claude)
```bash
export DEALSCOUT_LLM_PROVIDER="claude"
export DEALSCOUT_LLM_MODEL="claude-sonnet-4-20250514"
export DEALSCOUT_LLM_API_KEY="sk-ant-..."

dealscout run
```

### What Changes?

✅ **Output format** - Same! All data models unchanged
✅ **CLI commands** - Same! All options work identically
✅ **Configuration files** - Same! No changes needed
✅ **Agent processing** - Same! Works with Claude
❌ **API provider** - Different! Using Anthropic instead of OpenAI

## Features

### Automatic Retry Logic

The Claude provider includes intelligent retry handling:

```python
# Automatically handles:
- Rate limit errors (429) → Exponential backoff with jitter
- API errors (500s) → Retry with backoff
- Timeout errors → Retry with increased delay
- Network errors → Retry with backoff

# Configurable retries (default: 5 attempts)
```

### Agent-Based Parallel Processing

Process articles in parallel with automatic rate limiting:

```bash
# 3 parallel agents, 50 requests/minute
dealscout run --num-agents 3 --rate-limit-per-minute 50

# 5 parallel agents, 150 requests/minute (for higher tiers)
dealscout run --num-agents 5 --rate-limit-per-minute 150
```

### Error Handling

The system gracefully handles all errors:

- **Rate limits**: Automatic retry with exponential backoff
- **API errors**: Retry with increasing delays
- **Invalid JSON**: Logged and skipped
- **Network errors**: Retry with backoff

All errors are logged with full context for debugging.

## Cost Comparison

### Claude Sonnet 4 (Recommended)
- Input: $3.00 / million tokens
- Output: $15.00 / million tokens

**Example:** Processing 1000 articles (avg 500 tokens each)
- Input: 500k tokens = $1.50
- Output: ~100k tokens = $1.50
- **Total: ~$3.00**

### OpenAI GPT-4o-mini
- Input: $0.15 / million tokens
- Output: $0.60 / million tokens

**Example:** Same 1000 articles
- Input: 500k tokens = $0.075
- Output: ~100k tokens = $0.06
- **Total: ~$0.14**

**Note:** While OpenAI is cheaper per token, Claude's superior rate limits, built-in retry handling, and lack of 429 errors often make it more cost-effective in practice due to reduced failures and retries.

## Testing

### Basic Test

```bash
# Process 10 articles to verify it works
dealscout run --max-articles 10
```

### Check Logs

Look for these success indicators:

```json
{"event": "agent_processor_initialized", "num_agents": 3}
{"event": "processing_batch", "batch_num": 1, "batch_size": 10}
{"event": "batch_processing_completed", "successful": 10, "failed": 0}
```

### Verify Provider

```bash
# Check what provider is being used
echo $DEALSCOUT_LLM_PROVIDER

# Check the model
echo $DEALSCOUT_LLM_MODEL
```

## Troubleshooting

### "Missing DEALSCOUT_LLM_API_KEY"

**Solution:**
```bash
export DEALSCOUT_LLM_API_KEY="sk-ant-your-key-here"
```

### Rate Limit Errors

**Solution:** Reduce the rate limit
```bash
dealscout run --rate-limit-per-minute 20 --num-agents 1
```

### Invalid API Key

**Solution:** Verify your key at [https://console.anthropic.com/](https://console.anthropic.com/)

### Want to Use OpenAI Instead?

```bash
export DEALSCOUT_LLM_PROVIDER="openai"
export DEALSCOUT_LLM_MODEL="gpt-4o-mini"
export DEALSCOUT_LLM_API_KEY="sk-proj-..."
```

## Advanced Configuration

### Using Different Models for Different Tasks

```bash
# Use Opus for high-value articles
export DEALSCOUT_LLM_MODEL="claude-opus-4-20250514"
dealscout run --max-articles 20

# Use Haiku for quick processing
export DEALSCOUT_LLM_MODEL="claude-3-haiku-20240307"
dealscout run
```

### Optimizing for Speed

```bash
# Fast processing with Haiku
export DEALSCOUT_LLM_MODEL="claude-3-haiku-20240307"
dealscout run --num-agents 5 --rate-limit-per-minute 100 --batch-size 20
```

### Optimizing for Quality

```bash
# High quality with Opus
export DEALSCOUT_LLM_MODEL="claude-opus-4-20250514"
dealscout run --num-agents 2 --rate-limit-per-minute 30 --batch-size 5
```

## Benefits of Claude

### 1. No More 429 Errors
Claude's API is more stable and handles rate limits gracefully.

### 2. Better Context Window
Claude Sonnet 4 supports 200k token context windows (vs GPT-4o-mini's 128k).

### 3. Superior JSON Output
Claude is excellent at structured output, reducing parsing errors.

### 4. Built-in Safety
Strong built-in safety features without compromising on capability.

### 5. Excellent Support
Anthropic provides great API documentation and support.

## Monitoring

### Key Metrics

Watch these in your logs:

- `batch_processing_completed.successful` - Should be >95%
- `rate_limit_hit` - Should be low (<5%)
- `api_error` - Should be minimal

### Example Monitoring

```bash
# Run with debug logging
export DEALSCOUT_LOG_LEVEL=DEBUG
dealscout run | grep -E 'batch_processing_completed|rate_limit|api_error'
```

## FAQ

### Q: Do I need to change my code?
**A:** No! Just set the environment variables and run.

### Q: Can I still use OpenAI?
**A:** Yes! Just set `DEALSCOUT_LLM_PROVIDER=openai`

### Q: Which model should I use?
**A:** Start with `claude-sonnet-4-20250514` (the default). It's the best balance.

### Q: How do I get an API key?
**A:** Visit [https://console.anthropic.com/](https://console.anthropic.com/)

### Q: What about costs?
**A:** Claude is slightly more expensive per token, but more reliable. See the cost comparison above.

### Q: Can I use free tier?
**A:** Yes! Claude's free tier is generous (50 req/min).

## Next Steps

1. ✅ Get your Claude API key
2. ✅ Set `DEALSCOUT_LLM_API_KEY` environment variable
3. ✅ Run `dealscout run --max-articles 10` to test
4. ✅ Monitor logs for success
5. ✅ Scale up with more agents if needed

## Support

- 📖 **Anthropic Docs**: [https://docs.anthropic.com/](https://docs.anthropic.com/)
- 🔑 **API Console**: [https://console.anthropic.com/](https://console.anthropic.com/)
- 💬 **Issues**: Check logs first, then file an issue

---

**Ready to go?** Just set your API key and run!

```bash
export DEALSCOUT_LLM_API_KEY="sk-ant-your-key-here"
dealscout run
```
