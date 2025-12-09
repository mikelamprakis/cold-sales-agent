# Cold Sales Agent - Architecture & Design

## Overview

The Cold Sales Agent is an AI-powered multi-agent system that generates and sends personalized cold sales emails. It uses a hybrid approach combining **agent-of-agents** (dynamic AI-driven tool selection) and **manual orchestration** (deterministic pipelines) patterns.

## Project Structure

```
src/cold_sales_agent/
├── agents/                    # Agent implementations
│   ├── base/                  # Core agent infrastructure
│   │   ├── agent.py          # Base Agent class
│   │   ├── llm_client.py     # LLM execution engine
│   │   └── result.py         # Result wrapper class
│   ├── sales/                 # Sales email generation agents
│   │   ├── structured_sales_agents.py  # Professional, Engaging, Busy agents
│   │   └── ...
│   ├── email/                 # Email processing agents
│   │   ├── subject_writer_agent.py
│   │   ├── html_converter_agent.py
│   │   └── email_sender_agent.py
│   └── research/              # Research agents (agent-of-agents pattern)
│       ├── prospect_research_agent.py
│       └── research_tools.py
├── managers/                  # Orchestration layer
│   ├── enhanced_sales_manager.py    # Main workflow orchestrator
│   └── enhanced_guardrail_manager.py # Content validation
├── config/                     # Configuration
│   ├── settings.py            # Environment-based settings
│   ├── model_manager.py       # Multi-provider LLM management
│   └── model_utils.py         # Model wrapper classes
├── models/                     # Pydantic structured output models
│   └── structured_outputs.py  # SalesEmail, EmailAnalysis, etc.
├── utils/                      # Utility functions
│   ├── decorators.py          # Decorator functions
│   ├── guardrail_models.py    # Guardrail data models
│   ├── structured_output.py   # Output extraction utilities
│   ├── error_handling.py      # Error handling utilities
│   ├── logger.py              # Logging utilities
│   └── utils.py               # General utilities
├── prompts/                   # Prompt templates
│   └── prompts.py             # All agent prompts
└── tools/                      # External integrations
    └── email_tools.py         # SMTP/SES email sending
```

## System Architecture

### High-Level Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    Entry Point (main.py)                     │
│  - Loads settings from environment                           │
│  - Initializes ModelManager                                  │
│  - Creates LLMClient instance                                │
│  - Instantiates EnhancedSalesManager                         │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              EnhancedSalesManager                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Phase 1: Research (Agent-of-Agents Pattern)        │   │
│  │  - ProspectResearchAgent                             │   │
│  │    └─> Dynamically selects research tools            │   │
│  │        • CompanyWebsiteAnalyzer                      │   │
│  │        • LinkedInCompanyAnalyzer                     │   │
│  │        • NewsAndPressAnalyzer                        │   │
│  │        • CompetitorAnalyzer                          │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Phase 2: Email Generation (Manual Orchestration)    │   │
│  │  1. Generate → 3 sales agents (parallel)            │   │
│  │  2. Analyze → EmailAnalyzerAgent                     │   │
│  │  3. Select → Best email based on score               │   │
│  │  4. Subject → StructuredSubjectWriterAgent           │   │
│  │  5. Convert → HTMLConverterAgent                     │   │
│  │  6. Send → EmailTools                                │   │
│  └──────────────────────────────────────────────────────┘   │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    LLMClient                                 │
│  - Executes agents via OpenAI API                           │
│  - Handles structured outputs                               │
│  - Manages tool calling (agent-of-agents)                   │
│  - Caches OpenAI client for performance                     │
└─────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Agent System

#### Base Agent (`agents/base/agent.py`)
- **Purpose**: Foundation for all agents
- **Key Attributes**:
  - `name`: Agent identifier
  - `instructions`: System prompt for the agent
  - `model`: LLM model to use (optional)
  - `output_type`: Pydantic model for structured outputs
  - `input_guardrails`: List of validation functions
  - `tools`: List of callable tools (for agent-of-agents)

#### LLMClient (`agents/base/llm_client.py`)
- **Purpose**: Execution engine for agents
- **Key Methods**:
  - `run()`: Main entry point - routes to simple or tool-enabled execution
  - `_run_simple()`: Direct LLM call without tools
  - `_run_with_tools()`: Agent-of-agents pattern with dynamic tool selection
- **Features**:
  - Structured output support (Pydantic models)
  - Tool calling with iterative execution
  - Schema validation for OpenAI's strict JSON mode
  - Token usage tracking

#### Result (`agents/base/result.py`)
- **Purpose**: Wrapper for agent execution results
- **Contains**:
  - `output`: The actual result (structured or raw)
  - `model`: Model used
  - `tokens_used`: Token consumption
  - `is_structured`: Whether output is a Pydantic model
  - `tool_calls_made`: Number of tool invocations
  - `tools_used`: List of tools called

### 2. Agent Types

#### Sales Agents (`agents/sales/structured_sales_agents.py`)
- **StructuredProfessionalSalesAgent**: Formal, serious tone
- **StructuredEngagingSalesAgent**: Witty, engaging tone
- **StructuredBusySalesAgent**: Concise, direct tone
- **EmailAnalyzerAgent**: Evaluates email effectiveness
- **StructuredSubjectWriterAgent**: Generates subject lines

#### Email Agents (`agents/email/`)
- **HTMLConverterAgent**: Converts plain text to HTML
- **HTMLEmailSenderAgent**: Sends HTML emails via tools
- **SubjectWriterAgent**: Legacy subject generation

#### Research Agents (`agents/research/`)
- **ProspectResearchAgent**: Orchestrator (agent-of-agents pattern)
  - Uses 4 research tools dynamically
  - AI decides which tools to call and when
- **Research Tools**:
  - `CompanyWebsiteAnalyzer`: Extracts company info from website
  - `LinkedInCompanyAnalyzer`: Analyzes LinkedIn profile
  - `NewsAndPressAnalyzer`: Finds recent news
  - `CompetitorAnalyzer`: Analyzes competitive position

### 3. Orchestration Layer

#### EnhancedSalesManager (`managers/enhanced_sales_manager.py`)
- **Purpose**: Main workflow orchestrator
- **Key Methods**:
  - `send_personalized_cold_email()`: Hybrid workflow (research + email)
  - `send_structured_cold_email()`: Email-only workflow
  - `_run_research_phase()`: Agent-of-agents research
  - `_run_email_generation_phase()`: Manual orchestration pipeline

**Workflow**:
1. **Research Phase** (if enabled):
   - ProspectResearchAgent dynamically selects research tools
   - AI decides order and frequency of tool calls
   - Results aggregated into research summary

2. **Email Generation Phase**:
   - Generate 3 email variations (parallel)
   - Analyze all emails for effectiveness
   - Select best email based on score
   - Generate subject line with alternatives
   - Convert to HTML
   - Send via SMTP

#### EnhancedGuardrailManager (`managers/enhanced_guardrail_manager.py`)
- **Purpose**: Content validation and safety
- **Guardrails**:
  - Content Safety: Spam detection, inappropriate content
  - Business Context: Competitor mentions, brand compliance
  - Personal Data: PII detection, privacy protection
- **Usage**: Applied to all sales agents as input guardrails

### 4. Configuration

#### Settings (`config/settings.py`)
- Loads from environment variables
- Contains: API keys, email config, LLM parameters
- Uses dataclass for type safety

#### ModelManager (`config/model_manager.py`)
- Manages multiple LLM providers:
  - OpenAI (gpt-4o-mini, gpt-4o)
  - DeepSeek (deepseek-chat)
  - Gemini (gemini-2.0-flash)
  - Groq/Llama (llama-3.3-70b-versatile)
- Creates pre-configured AsyncOpenAI clients
- Returns LLMClient instances for each provider

### 5. Structured Outputs

#### Models (`models/structured_outputs.py`)
- **SalesEmail**: Email structure (subject, body, tone, CTA, etc.)
- **EmailAnalysis**: Effectiveness metrics (score, strengths, weaknesses)
- **EmailSubject**: Subject line with alternatives
- **ProspectResearch**: Research findings aggregation
- **Guardrail Models**: ContentSafetyCheck, BusinessContextCheck, PersonalDataCheck

All models use Pydantic for validation and have `fallback()` classmethods for error handling.

## Design Patterns

### 1. Agent-of-Agents Pattern

**Used in**: Prospect Research Phase

**How it works**:
- ProspectResearchAgent has 4 research tools
- LLMClient converts tools to OpenAI function definitions
- LLM dynamically decides which tools to call
- Iterative execution: LLM → tool call → result → LLM → tool call → ...
- Continues until LLM decides it has enough information

**Benefits**:
- Flexible, exploratory workflow
- AI adapts to different company types
- Can call same tool multiple times if needed

### 2. Manual Orchestration Pattern

**Used in**: Email Generation Phase

**How it works**:
- Fixed sequence of steps
- Each step runs after previous completes
- Predictable, deterministic flow
- Easy to debug and test

**Benefits**:
- Reliable, consistent results
- Clear control flow
- Easy to modify pipeline

### 3. Structured Output Pattern

**How it works**:
- Agents define Pydantic models as `output_type`
- LLMClient converts to OpenAI JSON schema
- OpenAI returns structured JSON
- Parsed into Pydantic models
- Fallback handling for non-structured responses

**Benefits**:
- Type-safe outputs
- Validation built-in
- Consistent data structures

## Data Flow

### Research Phase Flow
```
User Input (company, role)
    ↓
ProspectResearchAgent.run()
    ↓
LLMClient._run_with_tools()
    ↓
OpenAI API (with tool definitions)
    ↓
LLM decides: "I need to analyze website"
    ↓
_execute_tool_call(CompanyWebsiteAnalyzer)
    ↓
Tool result added to conversation
    ↓
OpenAI API (with tool results)
    ↓
LLM decides: "I need LinkedIn info"
    ↓
_execute_tool_call(LinkedInCompanyAnalyzer)
    ↓
... (iterative until LLM says "done")
    ↓
Final structured output: ProspectResearch
```

### Email Generation Flow
```
Enhanced Prompt (with research)
    ↓
Parallel Execution:
  ├─> StructuredProfessionalSalesAgent → SalesEmail
  ├─> StructuredEngagingSalesAgent → SalesEmail
  └─> StructuredBusySalesAgent → SalesEmail
    ↓
Parallel Analysis:
  ├─> EmailAnalyzerAgent → EmailAnalysis
  ├─> EmailAnalyzerAgent → EmailAnalysis
  └─> EmailAnalyzerAgent → EmailAnalysis
    ↓
Select best email (highest score)
    ↓
StructuredSubjectWriterAgent → EmailSubject
    ↓
HTMLConverterAgent → HTML string
    ↓
EmailTools.send_html_email() → SMTP
```

## Agent Responsibilities

| Agent | Responsibility | Output Type | Pattern |
|-------|---------------|-------------|---------|
| ProspectResearchAgent | Orchestrate research | ProspectResearch | Agent-of-agents |
| CompanyWebsiteAnalyzer | Extract company info | String | Simple |
| LinkedInCompanyAnalyzer | Analyze LinkedIn | String | Simple |
| NewsAndPressAnalyzer | Find recent news | String | Simple |
| CompetitorAnalyzer | Competitive analysis | String | Simple |
| StructuredProfessionalSalesAgent | Generate formal email | SalesEmail | Simple |
| StructuredEngagingSalesAgent | Generate engaging email | SalesEmail | Simple |
| StructuredBusySalesAgent | Generate concise email | SalesEmail | Simple |
| EmailAnalyzerAgent | Evaluate email quality | EmailAnalysis | Simple |
| StructuredSubjectWriterAgent | Generate subject line | EmailSubject | Simple |
| HTMLConverterAgent | Convert to HTML | String | Simple |
| HTMLEmailSenderAgent | Send email | Dict | Tool-based |

## Key Design Decisions

1. **Instance-based LLMClient**: Caches OpenAI client for performance
2. **Hybrid Patterns**: Agent-of-agents for research, manual for email
3. **Structured Outputs**: Pydantic models ensure type safety
4. **Guardrails**: Input validation before agent execution
5. **Fallback Handling**: Graceful degradation when structured output fails
6. **Multi-Provider Support**: ModelManager abstracts LLM providers
7. **Separation of Concerns**: Clear boundaries between agents, managers, tools

## Extension Points

- **New Agents**: Extend `Agent` class, add to appropriate directory
- **New Tools**: Add callable functions to agent's `tools` list
- **New Providers**: Add to `ModelManager._initialize_models()`
- **New Guardrails**: Add to `EnhancedGuardrailManager`
- **New Output Types**: Create Pydantic model, add to agent's `output_type`

