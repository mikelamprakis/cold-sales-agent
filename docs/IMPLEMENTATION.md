# Cold Sales Agent - Implementation Guide

This document explains the code implementation, focusing on what each function does and how components interact.

## Core Execution Engine

### LLMClient (`agents/base/llm_client.py`)

The `LLMClient` is the execution engine that runs all agents. It handles both simple LLM calls and complex agent-of-agents tool calling.

#### `run(agent: Agent, prompt: str) -> Result`
**Purpose**: Main entry point for executing any agent.

**Flow**:
1. Checks if agent has tools
2. Routes to `_run_with_tools()` if tools exist (agent-of-agents)
3. Routes to `_run_simple()` if no tools (standard execution)

**Returns**: `Result` object with output, metadata, and tool usage info.

#### `_run_simple(agent: Agent, prompt: str) -> Result`
**Purpose**: Execute agent without tools (direct LLM call).

**Steps**:
1. Build initial messages (system + user prompt)
2. Build API parameters (model, temperature, etc.)
3. Add structured output config if agent has `output_type`
4. Call OpenAI API
5. Parse response (structured or raw)
6. Return `Result` with metadata

**Key Helpers**:
- `_build_initial_messages()`: Creates system/user message list
- `_build_api_params_for_simple()`: Builds API parameters
- `_prepare_structured_output_config()`: Adds JSON schema for structured outputs
- `_extract_response_content()`: Extracts and validates content
- `_process_simple_response()`: Parses and creates Result

#### `_run_with_tools(agent: Agent, prompt: str) -> Result`
**Purpose**: Execute agent-of-agents pattern with dynamic tool selection.

**Flow**:
1. Convert agent tools to OpenAI function definitions
2. Build initial messages
3. **Iterative Loop** (up to `max_tool_iterations`):
   - Call OpenAI API with tools
   - Check if LLM wants to call tools
   - Execute each tool call
   - Add tool results to conversation
   - Continue until LLM says "done" or max iterations
4. Extract final output (structured or raw)
5. Return Result with tool usage metadata

**Key Helpers**:
- `_convert_tools_to_openai_functions()`: Transforms Python functions to OpenAI format
- `_build_api_params_for_tools()`: Builds API params with tool definitions
- `_add_assistant_message()`: Adds assistant response to conversation
- `_handle_tool_calls()`: Processes all tool calls from a message
- `_execute_tool_call()`: Executes single tool with error handling
- `_create_final_result()`: Creates Result with all metadata

#### `_convert_tools_to_openai_functions(tools: List[Callable]) -> List[Dict]`
**Purpose**: Convert Python functions to OpenAI function calling format.

**Process**:
1. For each tool function:
   - Extract name and docstring (description)
   - Parse function signature for parameters
   - Build JSON schema for parameters
   - Return OpenAI function definition dict

**Returns**: List of function definitions compatible with OpenAI API.

#### `_execute_tool_call(tool_call, agent, prompt, messages) -> Tuple[bool, str]`
**Purpose**: Execute a single tool call from the LLM.

**Steps**:
1. Extract tool name and arguments from OpenAI response
2. Find matching tool function in agent's tools list
3. Parse JSON arguments
4. Execute tool (handles both sync and async)
5. Add tool result to messages list
6. Return success status and tool name

**Error Handling**: Catches exceptions, adds error message to conversation.

#### `_prepare_structured_output_config(agent, messages) -> Optional[Dict]`
**Purpose**: Prepare OpenAI's structured output configuration.

**Process**:
1. Check if agent has `output_type` (Pydantic model)
2. Get Pydantic JSON schema
3. Clean schema with `_ensure_strict_schema()` (OpenAI requirements)
4. Add instruction to messages
5. Return `response_format` dict for API

**Returns**: `None` if no structured output, otherwise dict with JSON schema.

#### `_parse_structured_output(raw_output, agent, has_structured_output) -> Any`
**Purpose**: Parse structured output from raw API response.

**Process**:
1. If no structured output expected, return raw text
2. Try to parse JSON
3. Instantiate Pydantic model from JSON
4. Return structured model or raw text (fallback)

**Error Handling**: Falls back to raw text if parsing fails.

### Schema Cleaning (`_ensure_strict_schema()`)

**Purpose**: Make Pydantic schemas compatible with OpenAI's strict JSON mode.

**Requirements**:
- All objects must have `additionalProperties: false`
- `$ref` entries cannot have extra keywords (description, etc.)
- Recursively processes nested objects, arrays, and definitions

**Why needed**: OpenAI's strict mode is very particular about schema format.

## Agent Base Class

### Agent (`agents/base/agent.py`)

#### `__init__(name, instructions, model, output_type, input_guardrails, tools)`
**Purpose**: Initialize an agent with all its configuration.

**Parameters**:
- `name`: Human-readable identifier
- `instructions`: System prompt (defines agent behavior)
- `model`: Optional model override
- `output_type`: Optional Pydantic model for structured outputs
- `input_guardrails`: List of validation functions
- `tools`: List of callable functions (for agent-of-agents)

#### `as_tool(tool_name, tool_description, runner) -> Callable`
**Purpose**: Convert agent into a tool that other agents can call.

**Returns**: Async function that:
1. Takes a prompt string
2. Calls the agent via LLMClient
3. Returns result as string

**Usage**: Enables agent-of-agents pattern (agents calling other agents).

## Orchestration Layer

### EnhancedSalesManager (`managers/enhanced_sales_manager.py`)

#### `__init__(settings, llm_client)`
**Purpose**: Initialize all agents and dependencies.

**Initializes**:
- Email tools (SMTP configuration)
- Guardrail manager (content validation)
- 3 sales agents (professional, engaging, busy)
- Email analyzer agent
- Subject writer agent
- HTML converter agent
- Email sender agent
- Prospect research agent

#### `send_personalized_cold_email(company_name, target_role, verbose) -> Dict`
**Purpose**: Hybrid workflow combining research and email generation.

**Flow**:
1. **Research Phase**: `_run_research_phase()`
   - ProspectResearchAgent runs with tools
   - AI dynamically selects research tools
   - Results aggregated
2. **Email Phase**: `_run_email_generation_phase()`
   - Builds enhanced prompt with research
   - Calls `send_structured_cold_email()`
3. **Enhancement**: Adds research metadata to result

**Returns**: Comprehensive dict with both phases' results.

#### `send_structured_cold_email(message, verbose, llm_client) -> Dict`
**Purpose**: Email generation pipeline (manual orchestration).

**Steps**:
1. **Generate**: `_generate_structured_emails()`
   - Runs 3 sales agents in parallel
   - Extracts structured outputs with fallbacks
2. **Analyze**: `_analyze_emails()`
   - Runs email analyzer on each email
   - Extracts analysis with fallbacks
3. **Select**: `_select_best_structured_email()`
   - Scores emails based on multiple factors
   - Selects highest scoring email
4. **Subject**: Runs subject writer agent
   - Extracts structured subject with fallback
5. **Convert**: Runs HTML converter agent
6. **Send**: Calls email tools to send

**Returns**: Dict with selected email, analysis, subject options, and all generated emails.

#### `_generate_structured_emails(message, llm_client) -> List[SalesEmail]`
**Purpose**: Generate emails from all three sales agents in parallel.

**Implementation**:
- Uses `asyncio.gather()` for parallel execution
- Extracts structured outputs using `extract_structured_outputs()`
- Handles fallbacks gracefully

**Returns**: List of 3 `SalesEmail` objects.

#### `_analyze_emails(emails, llm_client) -> List[EmailAnalysis]`
**Purpose**: Analyze all emails for effectiveness.

**Implementation**:
- Runs email analyzer on each email in parallel
- Extracts structured analyses with fallbacks

**Returns**: List of `EmailAnalysis` objects.

#### `_select_best_structured_email(emails, analyses) -> Tuple[SalesEmail, EmailAnalysis]`
**Purpose**: Select best email using scoring algorithm.

**Scoring Formula**:
```
score = (
    effectiveness_score * 0.4 +
    expected_response_rate * 0.3 +
    personalization_bonus * 0.2 +
    cta_bonus * 0.1
)
```

**Returns**: Tuple of best email and its analysis.

#### `_run_research_phase(company_name, target_role) -> Tuple[Result, Any]`
**Purpose**: Execute agent-of-agents research phase.

**Flow**:
1. Build research prompt
2. Run ProspectResearchAgent (has 4 tools)
3. LLMClient handles tool calling dynamically
4. Extract structured research output

**Returns**: Result object and parsed research data.

#### `_get_research_summary(prospect_data, company_name) -> str`
**Purpose**: Format research data into prompt-friendly summary.

**Handles**: Both structured (Pydantic) and raw (string) outputs.

### EnhancedGuardrailManager (`managers/enhanced_guardrail_manager.py`)

#### `create_content_safety_guardrail() -> Callable`
**Purpose**: Create guardrail function for content safety.

**Implementation**:
- Runs content safety agent
- Checks for spam indicators, inappropriate content
- Returns `GuardrailFunctionOutput` with tripwire status

**Usage**: Applied as input guardrail to sales agents.

#### `create_business_context_guardrail() -> Callable`
**Purpose**: Create guardrail for business context validation.

**Checks**: Competitor mentions, off-brand messaging, compliance issues.

#### `create_personal_data_guardrail() -> Callable`
**Purpose**: Create guardrail for PII detection.

**Checks**: Personal names, sensitive data.

#### `get_sales_guardrails() -> List[Callable]`
**Purpose**: Get standard set of guardrails for sales agents.

**Returns**: List of all three guardrail functions.

## Utility Functions

### Structured Output Extraction (`utils/structured_output.py`)

#### `extract_structured_output(result, expected_type, fallback_factory) -> T`
**Purpose**: Extract structured output from Result with fallback handling.

**Process**:
1. Check if result is structured and matches expected type
2. If yes, return directly
3. If no, try model's `fallback()` classmethod
4. If that fails, use provided `fallback_factory`
5. If no factory, create minimal fallback

**Why needed**: LLMs sometimes return non-structured output despite schema.

#### `extract_structured_outputs(results, expected_type, fallback_factory) -> List[T]`
**Purpose**: Extract structured outputs from list of Results.

**Implementation**: Maps `extract_structured_output()` over results list.

#### `_create_minimal_fallback(model_type, raw_output) -> T`
**Purpose**: Create minimal Pydantic instance from raw output.

**Process**:
1. Get all field defaults from model
2. Try to use raw output for text fields (body, content)
3. Create instance with defaults
4. Fallback to `model_validate()` if that fails

### Error Handling (`utils/error_handling.py`)

#### `handle_llm_error(agent_name, exception, context, verbose) -> str`
**Purpose**: Handle LLM-related errors with consistent formatting.

**Handles**:
- `OpenAIError`: Extracts status code and message
- `JSONDecodeError`: JSON parsing errors
- `ValueError`: Validation errors
- Generic exceptions

**Returns**: User-friendly error message.

#### `safe_execute(func, agent_name, default_return, context, verbose) -> Any`
**Purpose**: Safely execute function with error handling.

**Returns**: Function result or `default_return` if execution fails.

### Logger (`utils/logger.py`)

#### `log(message, verbose_only=False)`
**Purpose**: Log message (respects verbose flag).

#### `error(message)`
**Purpose**: Log error message (always shown).

#### `warn(message)`
**Purpose**: Log warning message.

#### `set_verbose(enabled)`
**Purpose**: Enable/disable verbose logging.

## Configuration

### Settings (`config/settings.py`)

#### `load_settings() -> Settings`
**Purpose**: Load settings from environment variables.

**Process**:
1. Load `.env` file
2. Extract all required/optional settings
3. Validate required settings
4. Return `Settings` dataclass instance

**Uses**: `get_or_else_raise()` for required settings.

### ModelManager (`config/model_manager.py`)

#### `_initialize_models()`
**Purpose**: Initialize clients for all LLM providers.

**Process**:
1. Check for API keys (OpenAI, DeepSeek, Google, Groq)
2. Create `AsyncOpenAI` clients with provider-specific base URLs
3. Store clients and model names in dictionaries

#### `get_llm_client(model_name) -> LLMClient`
**Purpose**: Get LLMClient instance for specific model.

**Process**:
1. Determine provider from model name
2. Get or create client for that provider
3. Return LLMClient with appropriate configuration

**Supports**: OpenAI, DeepSeek, Gemini, Groq models.

## Email Tools

### EmailTools (`tools/email_tools.py`)

#### `send_html_email(html_body, subject) -> Dict`
**Purpose**: Send HTML email via configured provider.

**Current Support**: SMTP only (SendGrid removed).

**Process**:
1. Check provider (defaults to 'smtp')
2. Call `_send_via_smtp()`
3. Return status dict

#### `_send_via_smtp(body, subject, is_html) -> Dict`
**Purpose**: Send email via SMTP.

**Process**:
1. Create MIMEMultipart message
2. Set headers (From, To, Subject)
3. Attach body (HTML or plain)
4. Connect to SMTP server
5. Start TLS
6. Login (if password provided)
7. Send message

**Returns**: Status dict with success/error message.

## Research Agents

### ProspectResearchAgent (`agents/research/prospect_research_agent.py`)

#### `__init__(settings, runner)`
**Purpose**: Initialize research agent with 4 research tools.

**Tools Created**:
- `analyze_company_website`: CompanyWebsiteAnalyzer as tool
- `analyze_linkedin_profile`: LinkedInCompanyAnalyzer as tool
- `analyze_recent_news`: NewsAndPressAnalyzer as tool
- `analyze_competitive_position`: CompetitorAnalyzer as tool

**Pattern**: Uses `as_tool()` to convert agents into callable tools.

## Function Call Flow Examples

### Simple Agent Execution
```
LLMClient.run(agent, prompt)
  → _run_simple(agent, prompt)
    → _build_initial_messages(agent, prompt)
    → _build_api_params_for_simple(model, messages, agent)
      → _prepare_structured_output_config(agent, messages)
    → client.chat.completions.create(**api_params)
    → _process_simple_response(response, agent, model, has_structured_output)
      → _extract_response_content(response)
      → _parse_structured_output(raw_output, agent, has_structured_output)
    → Result(output, model, tokens_used, is_structured)
```

### Agent-of-Agents Execution
```
LLMClient.run(agent_with_tools, prompt)
  → _run_with_tools(agent, prompt)
    → _convert_tools_to_openai_functions(agent.tools)
    → _build_initial_messages(agent, prompt)
    → Loop (max_iterations):
        → _build_api_params_for_tools(model, messages, functions)
        → client.chat.completions.create(**api_params)
        → _add_assistant_message(messages, response.choices[0].message)
        → If tool_calls exist:
            → _handle_tool_calls(tool_calls, agent, prompt, messages, tools_used)
              → For each tool_call:
                  → _execute_tool_call(tool_call, agent, prompt, messages)
                    → Find tool function
                    → Execute tool (sync or async)
                    → Add result to messages
        → Check if done or max iterations
    → _get_final_output_with_structured_format(...)
    → _create_final_result(output, model, tokens_used, has_structured_output, tool_calls_made, tools_used)
```

### Email Generation Pipeline
```
EnhancedSalesManager.send_structured_cold_email(message)
  → _generate_structured_emails(message)
    → asyncio.gather(
        llm_client.run(professional_agent, message),
        llm_client.run(engaging_agent, message),
        llm_client.run(busy_agent, message)
      )
    → extract_structured_outputs(results, SalesEmail)
  → _analyze_emails(emails)
    → asyncio.gather(*[analyzer for each email])
    → extract_structured_outputs(results, EmailAnalysis)
  → _select_best_structured_email(emails, analyses)
  → llm_client.run(subject_writer, best_email.body)
  → extract_structured_output(subject_result, EmailSubject)
  → llm_client.run(html_converter, best_email.body)
  → email_tools.send_html_email(html_body, subject)
```

## Key Implementation Patterns

### 1. Parallel Execution
- Uses `asyncio.gather()` for concurrent agent runs
- Speeds up email generation (3 agents run simultaneously)

### 2. Fallback Handling
- All structured output extraction has fallbacks
- Models have `fallback()` classmethods
- Graceful degradation when LLM doesn't return structured output

### 3. Type Safety
- Extensive type hints throughout
- Pydantic models for validation
- Result wrapper for consistent return types

### 4. Error Recovery
- Try/except blocks with specific exception types
- Error messages added to conversation (for tool calls)
- Fallback to raw text when structured parsing fails

### 5. Resource Management
- LLMClient caches OpenAI client
- Reused across all agent executions
- Settings loaded once at startup

