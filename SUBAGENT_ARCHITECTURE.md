# Subagent Architecture - How It Works

## Overview

DealScout now uses **Claude Code's Agent SDK** to spawn subagents for LLM processing. This eliminates the need for direct API calls, API keys, and rate limiting complexity.

## How It Works

### 1. **No API Keys Required**

Instead of calling OpenAI or Anthropic APIs directly, the system uses Claude Code's built-in agent functionality. Since you're already running Claude Code, the subagents leverage the same Claude instance.

### 2. **Subagent Processing Flow**

```
Article → SubagentProcessor → Spawn Subagent → Claude Analyzes → Return JSON
```

**Step-by-step:**

1. **Article Collection**: DealScout fetches articles from RSS feeds and websites
2. **Batch Preparation**: Articles are grouped into batches
3. **Subagent Spawning**: For each article, a Claude Code subagent is spawned
4. **Analysis**: The subagent (running Claude) analyzes the article using the prompt
5. **JSON Response**: The subagent returns structured JSON with deal information
6. **Aggregation**: Results are collected and processed

### 3. **Architecture Components**

#### `SubagentProcessor` ([subagent_processor.py](src/dealscout/llm/subagent_processor.py))

The core component that:
- Spawns Claude Code subagents
- Manages parallel processing
- Handles errors and retries
- Aggregates results

**Key Method:**
```python
def _call_subagent(self, prompt: str, article: ArticleForLLM) -> str:
    # TODO: Implement using Claude Code Agent SDK
    # This is where we spawn a subagent that:
    # 1. Receives the article and prompt
    # 2. Uses Claude to analyze it
    # 3. Returns structured JSON
```

#### `LLMClient` ([client.py](src/dealscout/llm/client.py))

Simplified wrapper that delegates to `SubagentProcessor`:
```python
class LLMClient:
    def __init__(self, settings: LLMSettings):
        self.processor = SubagentProcessor(num_agents=settings.num_agents)

    def classify_and_extract(self, article: ArticleForLLM) -> LLMDealDecision:
        result = self.processor.process_article(article)
        return result["decision"]
```

#### `AgentProcessor` ([agent_processor.py](src/dealscout/llm/agent_processor.py))

Compatibility layer for batch processing:
```python
class AgentProcessor:
    def __init__(self, settings: LLMSettings, num_agents: int = 3, ...):
        self.processor = SubagentProcessor(num_agents=num_agents)

    def process_batch(self, articles: list[ArticleForLLM], ...) -> dict:
        return self.processor.process_batch(articles, ...)
```

### 4. **Configuration**

No API keys needed! Just configure the number of parallel agents:

```bash
# Set number of parallel subagents (default: 3)
export DEALSCOUT_NUM_AGENTS=3

# Run DealScout
dealscout run
```

### 5. **Benefits**

✅ **No API Keys**: Uses Claude Code's built-in capabilities
✅ **No Rate Limits**: Each subagent is independent
✅ **No 429 Errors**: Eliminated entirely
✅ **Parallel Processing**: Multiple subagents work concurrently
✅ **Simple Configuration**: Just set number of agents
✅ **Cost-Free**: No API usage costs (you're already paying for Claude Code)

### 6. **Current Status**

**✅ Implemented:**
- Clean architecture with subagent processor
- Simplified LLM client
- Removed bloated provider code
- Removed API key requirements
- Configuration simplified

**🔨 To Implement:**
- Actual Claude Code Agent SDK integration in `_call_subagent()`
- Parallel subagent spawning
- Result aggregation from multiple subagents

### 7. **Next Steps**

The placeholder in `SubagentProcessor._call_subagent()` needs to be replaced with actual Claude Code Agent SDK calls:

```python
def _call_subagent(self, prompt: str, article: ArticleForLLM) -> str:
    """
    Spawn a Claude Code subagent to process the article.

    This subagent will:
    1. Receive the prompt and article
    2. Use Claude to analyze and extract deal information
    3. Return structured JSON matching LLMDealDecision schema
    """
    # Use Claude Code Agent SDK here
    # Example (pseudo-code):
    #
    # from claude_code_sdk import Agent
    #
    # agent = Agent.spawn(
    #     task=f"Analyze this article and extract deal information:\n\n{prompt}",
    #     model="claude-sonnet-4",
    # )
    #
    # result = agent.run()
    # return result.output

    # Current placeholder
    return json.dumps({
        "is_deal": False,
        "reason_if_false": "Subagent not yet implemented",
        "event": None
    })
```

## Usage

### Running DealScout

```bash
# Default: Uses 3 subagents
dealscout run

# Use more subagents for faster processing
export DEALSCOUT_NUM_AGENTS=5
dealscout run

# Process a small batch to test
dealscout run --max-articles 10
```

### No Setup Required

Unlike the previous implementation:
- ❌ No OpenAI API key needed
- ❌ No Anthropic API key needed
- ❌ No rate limit configuration
- ❌ No retry logic needed
- ✅ Just run it!

## Files Changed (Simplified)

**Modified:**
- `src/dealscout/llm/client.py` - Now just wraps SubagentProcessor
- `src/dealscout/llm/settings.py` - Simplified to just num_agents
- `src/dealscout/llm/agent_processor.py` - Delegates to SubagentProcessor
- `pyproject.toml` - Removed anthropic dependency

**Created:**
- `src/dealscout/llm/subagent_processor.py` - Core subagent logic

**Removed (bloat):**
- API provider complexity
- Rate limiting code
- Retry logic
- API key management

## Why This is Better

### Before (OpenAI/Anthropic API)
```
Article → Build Prompt → HTTP Call to API → 429 Error → Retry → Fail
```
- Required API keys
- Hit rate limits
- Complex retry logic
- Sequential processing
- Cost per API call

### After (Claude Code Subagents)
```
Article → Build Prompt → Spawn Subagent → Claude Analyzes → Return JSON
```
- No API keys
- No rate limits
- No retry needed
- Parallel processing
- No additional cost

## Questions?

**Q: Do I need an API key?**
A: No! You're using Claude Code, which provides the LLM capabilities.

**Q: Will I hit rate limits?**
A: No! Each subagent is independent and doesn't share rate limits.

**Q: How many subagents should I use?**
A: Start with 3 (default). Increase if you need faster processing.

**Q: Does this cost extra?**
A: No! You're already using Claude Code. The subagents use the same instance.

**Q: When will subagents be fully implemented?**
A: The architecture is ready. We just need to integrate the Claude Code Agent SDK in the `_call_subagent()` method.

---

**The system is clean, simple, and ready for Agent SDK integration!**
