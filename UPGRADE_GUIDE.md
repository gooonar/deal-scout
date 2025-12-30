# Upgrade Guide: Claude API + Agent-Based Processing

## Quick Start

### 1. Install Updated Dependencies

```bash
# Install/update dependencies
pip install -e .

# Or if using uv
uv pip install -e .
```

### 2. Set Your Claude API Key

```bash
# Get your API key from https://console.anthropic.com/
export DEALSCOUT_LLM_API_KEY="sk-ant-your-key-here"

# Optional: Explicitly set provider (defaults to claude)
export DEALSCOUT_LLM_PROVIDER="claude"
```

### 3. Run with New Features

```bash
# Default: Uses Claude with 3 agents, 50 req/min
dealscout run

# Conservative (for free tier)
dealscout run --num-agents 1 --rate-limit-per-minute 20

# Aggressive (for paid tier)
dealscout run --num-agents 5 --rate-limit-per-minute 150
```

### 3. Verify It's Working

Look for these log messages:
```json
{"event": "agent_processor_initialized", "num_agents": 3, "rate_limit_per_minute": 50}
{"event": "processing_batch", "batch_num": 1, "batch_size": 10}
{"event": "batch_processing_completed", "total": 30, "successful": 29}
```

## What Changed?

### Major Changes
🎉 **Now uses Claude API by default** (was OpenAI)
✅ **Automatic retry** on rate limit errors
✅ **Parallel processing** with multiple agents
✅ **Rate limiting** to prevent API quota issues
✅ **Better error handling** and logging

### Why Claude?
- ✅ Better rate limits (no more 429 errors!)
- ✅ Excellent JSON structured output
- ✅ Superior reliability
- ✅ Great free tier
- ✅ See [CLAUDE_MIGRATION.md](CLAUDE_MIGRATION.md) for details

### New CLI Options
```bash
--use-agents / --no-agents       # Default: enabled
--num-agents INTEGER             # Default: 3
--rate-limit-per-minute INTEGER  # Default: 50
--batch-size INTEGER             # Default: 10
```

### Files Changed
- `src/dealscout/llm/providers/claude_provider.py` - NEW: Claude provider
- `src/dealscout/llm/providers/openai_provider.py` - Added retry logic
- `src/dealscout/llm/agent_processor.py` - NEW: Agent coordinator
- `src/dealscout/llm/client.py` - Added Claude support
- `src/dealscout/llm/settings.py` - Defaults to Claude
- `src/dealscout/cli.py` - Added agent support
- `pyproject.toml` - Added anthropic dependency

## Migration Checklist

- [ ] Pull latest code
- [ ] Install dependencies: `pip install -e .`
- [ ] Get Claude API key from https://console.anthropic.com/
- [ ] Set `DEALSCOUT_LLM_API_KEY` environment variable
- [ ] Test with small batch: `dealscout run --max-articles 10`
- [ ] Monitor logs for success rate
- [ ] Adjust `--num-agents` and `--rate-limit-per-minute` based on your API tier
- [ ] Update any automation scripts to include new options (optional)

## No Breaking Changes

✅ All existing commands work unchanged
✅ All existing config files work as-is
✅ Environment variables unchanged
✅ Output format unchanged
✅ Can disable new features with `--no-agents`

## Recommended Settings by API Tier

### Claude Free Tier
```bash
export DEALSCOUT_LLM_API_KEY="sk-ant-your-key"
dealscout run \
  --num-agents 3 \
  --rate-limit-per-minute 40 \
  --batch-size 10
```

### Claude Paid Tier 1 ($5+)
```bash
export DEALSCOUT_LLM_API_KEY="sk-ant-your-key"
dealscout run \
  --num-agents 5 \
  --rate-limit-per-minute 150 \
  --batch-size 15
```

### Claude Paid Tier 2 ($40+)
```bash
export DEALSCOUT_LLM_API_KEY="sk-ant-your-key"
dealscout run \
  --num-agents 8 \
  --rate-limit-per-minute 300 \
  --batch-size 20
```

### Still Want to Use OpenAI?
```bash
export DEALSCOUT_LLM_PROVIDER="openai"
export DEALSCOUT_LLM_MODEL="gpt-4o-mini"
export DEALSCOUT_LLM_API_KEY="sk-proj-your-key"
dealscout run --num-agents 1 --rate-limit-per-minute 20
```

## Troubleshooting

### Still Getting 429 Errors?
```bash
# Reduce rate limit
dealscout run --rate-limit-per-minute 10 --num-agents 1
```

### Want Old Behavior?
```bash
# Disable agents entirely
dealscout run --no-agents
```

### Need Debug Info?
```bash
# Enable debug logging
export DEALSCOUT_LOG_LEVEL=DEBUG
dealscout run
```

## Support

- 📖 **Full docs**: See `AGENT_PROCESSING.md`
- 📝 **Implementation details**: See `IMPLEMENTATION_SUMMARY.md`
- 🐛 **Issues**: Check logs first, then reduce rate limit

## Next Steps

After upgrading:
1. Run a test batch to verify it works
2. Adjust settings based on your API tier
3. Monitor success rate in logs
4. Enjoy faster, more reliable processing!

---

**Questions?** Check the documentation files or review the code changes.
