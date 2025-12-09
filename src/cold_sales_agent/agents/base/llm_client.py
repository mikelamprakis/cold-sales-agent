"""LLMClient for executing agents using OpenAI API."""

from __future__ import annotations

import inspect
import json
import os
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Type, Union

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.agents.base.result import Result
from cold_sales_agent.utils.logger import error, log

if TYPE_CHECKING:
    from cold_sales_agent.config.settings import Settings

# Type aliases for better readability
MessageDict = Dict[str, Any]
ApiParamsDict = Dict[str, Any]

# Default LLM API parameters (can be overridden via Settings)
DEFAULT_MAX_TOKENS = 1500
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TOP_P = 1.0
DEFAULT_FREQUENCY_PENALTY = 0.0
DEFAULT_PRESENCE_PENALTY = 0.0
DEFAULT_MAX_TOOL_ITERATIONS = 10


def _ensure_strict_schema(schema: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ensure JSON schema is compatible with OpenAI's strict JSON schema mode.
    
    Fixes:
    1. Adds additionalProperties: false to all object definitions
    2. Removes extra keywords from $ref entries (OpenAI doesn't allow description, etc. on $ref)
    3. Ensures definitions are properly formatted
    """
    if not isinstance(schema, dict):
        return schema
    
    # Create a copy to avoid modifying the original
    strict_schema: Dict[str, Any] = schema.copy()
    
    # If this is a $ref, remove all keywords except $ref (OpenAI requirement)
    if "$ref" in strict_schema:
        return {"$ref": strict_schema["$ref"]}
    
    # If this is an object type, ensure additionalProperties is set
    if strict_schema.get("type") == "object":
        strict_schema["additionalProperties"] = False
    
    # Recursively process properties
    if "properties" in strict_schema:
        strict_schema["properties"] = {
            key: _ensure_strict_schema(value)
            for key, value in strict_schema["properties"].items()
        }
    
    # Recursively process items (for arrays)
    if "items" in strict_schema:
        strict_schema["items"] = _ensure_strict_schema(strict_schema["items"])
    
    # Process definitions (for $ref) - ensure they're also strict
    if "$defs" in strict_schema:
        strict_schema["$defs"] = {
            key: _ensure_strict_schema(value)
            for key, value in strict_schema["$defs"].items()
        }
    elif "definitions" in strict_schema:
        # Handle both $defs (Pydantic v2) and definitions (older)
        strict_schema["definitions"] = {
            key: _ensure_strict_schema(value)
            for key, value in strict_schema["definitions"].items()
        }
    
    # Process allOf, anyOf, oneOf
    for keyword in ["allOf", "anyOf", "oneOf"]:
        if keyword in strict_schema:
            strict_schema[keyword] = [
                _ensure_strict_schema(item) for item in strict_schema[keyword]
            ]
    
    return strict_schema

class LLMClient:
    """
    LLMClient for executing agents using real OpenAI API calls.
    
    Instance-based design for better performance, testability, and resource management.
    The OpenAI client is cached and reused across all agent executions.
    """
    api_key: str
    default_model: str
    client: AsyncOpenAI
    max_tokens: int
    temperature: float
    top_p: float
    frequency_penalty: float
    presence_penalty: float
    max_tool_iterations: int
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        default_model: Optional[str] = None, 
        client: Optional[AsyncOpenAI] = None,
        settings: Optional['Settings'] = None
    ) -> None:
        """
        Create an LLMClient instance with API key and default model.
        
        Args:
            api_key: OpenAI API key (if None, loads from environment)
            default_model: Default model to use if agent doesn't specify one (if None, loads from environment)
            client: Optional pre-configured AsyncOpenAI client (useful for non-OpenAI providers)
            settings: Optional Settings object to use for LLM configuration
        """
        self.api_key: str = api_key
        self.default_model: str = default_model
        
        # Use settings if provided, otherwise use defaults
        if settings:
            self.max_tokens: int = settings.max_tokens
            self.temperature: float = settings.temperature
            self.top_p: float = settings.top_p
            self.frequency_penalty: float = settings.frequency_penalty
            self.presence_penalty: float = settings.presence_penalty
            self.max_tool_iterations: int = settings.max_tool_iterations
        else:
            self.max_tokens: int = DEFAULT_MAX_TOKENS
            self.temperature: float = DEFAULT_TEMPERATURE
            self.top_p: float = DEFAULT_TOP_P
            self.frequency_penalty: float = DEFAULT_FREQUENCY_PENALTY
            self.presence_penalty: float = DEFAULT_PRESENCE_PENALTY
            self.max_tool_iterations: int = DEFAULT_MAX_TOOL_ITERATIONS
        
        # Use provided client or create one
        if client is not None:
            self.client: AsyncOpenAI = client
        else:
            self.client: AsyncOpenAI = AsyncOpenAI(api_key=self.api_key)


    async def run(self, agent: Agent, prompt: str) -> Result:
        """Run an agent with a prompt using real OpenAI API calls.
        
        Supports both:
        - Simple agents (no tools): Direct LLM call
        - Agent-of-agents (with tools): LLM decides which tools to call
        
        Args:
            agent: The agent to run
            prompt: The input prompt
            
        Returns:
            A result object with final_output attribute and tool_calls_made list
        """
        has_tools: bool = hasattr(agent, 'tools') and agent.tools and len(agent.tools) > 0
        if has_tools:
            return await self._run_with_tools(agent, prompt)
        else:
            return await self._run_simple(agent, prompt)
    
        async def _run_simple(self, agent: Agent, prompt: str) -> Result:
            """Run a simple agent without tools (standard execution)."""
            model: str = agent.model or self.default_model
            has_structured_output: bool = hasattr(agent, 'output_type') and agent.output_type is not None
            log(f"🤖 {agent.name} → {model}")

            raw_output: Optional[str] = None
            try:
                client: AsyncOpenAI = self.client

                # Prepare the conversation messages
                messages: List[MessageDict] = self._build_initial_messages(agent, prompt)

                # Prepare API call parameters
                api_params: ApiParamsDict = self._build_api_params_for_simple(model, messages, agent)

                # Make the API call to OpenAI
                response = await client.chat.completions.create(**api_params)

                # Process response and return result
                return self._process_simple_response(response, agent, model, has_structured_output)

            except json.JSONDecodeError as e:
                error(f"JSON parsing error for {agent.name}: {e}")
                log(f"Raw output: {raw_output}", verbose_only=True)
                return Result(output=f"Error: Invalid JSON response")
            except OpenAIError as e:
                error(f"OpenAI API error for {agent.name}: {e}")
                log(f"Request details: model={model}, structured={has_structured_output}", verbose_only=True)
                return Result(output=f"Error: API request failed")
            except ValueError as e:
                error(f"Value error for {agent.name}: {e}")
                return Result(output=f"Error: {e}")
            except Exception as e:
                error(f"Unexpected error for {agent.name}: {e}")
                return Result(output=f"Error: {e}")

    async def _run_simple(self, agent: Agent, prompt: str) -> Result:
        """Run a simple agent without tools (standard execution)."""
        model: str = agent.model or self.default_model
        has_structured_output: bool = hasattr(agent, 'output_type') and agent.output_type is not None
        log(f"🤖 {agent.name} → {model}")
        
        raw_output: Optional[str] = None
        try:
            client: AsyncOpenAI = self.client
            
            # Prepare the conversation messages
            messages: List[MessageDict] = self._build_initial_messages(agent, prompt)

            # Prepare API call parameters
            api_params: ApiParamsDict = self._build_api_params_for_simple(model, messages, agent)

            # Make the API call to OpenAI
            response = await client.chat.completions.create(**api_params)

            # Process response and return result
            return self._process_simple_response(response, agent, model, has_structured_output)

        except json.JSONDecodeError as e:
            error(f"JSON parsing error for {agent.name}: {e}")
            log(f"Raw output: {raw_output}", verbose_only=True)
            return Result(output=f"Error: Invalid JSON response")
        except OpenAIError as e:
            error(f"OpenAI API error for {agent.name}: {e}")
            log(f"Request details: model={model}, structured={has_structured_output}", verbose_only=True)
            return Result(output=f"Error: API request failed")
        except ValueError as e:
            error(f"Value error for {agent.name}: {e}")
            return Result(output=f"Error: {e}")
        except Exception as e:
            error(f"Unexpected error for {agent.name}: {e}")
            return Result(output=f"Error: {e}")

    async def _run_with_tools(self, agent: Agent, prompt: str) -> Result:
        """
        Run an agent with tools (agent-of-agents pattern).

        This implements the true agent-of-agents pattern where the LLM dynamically decides:
        - Which tools to call
        - In what order
        - How many times
        - When to stop

        Uses OpenAI's function calling API for real dynamic tool selection.
        """
        log(f"🤖 {agent.name} (agent-of-agents, {len(agent.tools)} tools)")

        try:
            client: AsyncOpenAI = self.client
            model: str = agent.model or self.default_model
            has_structured_output: bool = hasattr(agent, 'output_type') and agent.output_type is not None

            # Convert tools to OpenAI function definitions
            functions: List[Dict[str, Any]] = self._convert_tools_to_openai_functions(agent.tools)

            # Prepare initial messages
            messages: List[MessageDict] = self._build_initial_messages(agent, prompt)

            # Track tool usage
            tool_calls_made: int = 0
            tools_used: List[str] = []
            max_iterations: int = self.max_tool_iterations
            iteration: int = 0

            # Loop until agent decides to stop calling tools
            while iteration < max_iterations:
                iteration += 1

                # Prepare API parameters and make call
                api_params: ApiParamsDict = self._build_api_params_for_tools(model, messages, functions)
                response = await client.chat.completions.create(**api_params)
                message = response.choices[0].message

                # Add assistant's message to conversation
                self._add_assistant_message(messages, message)

                # Check if model wants to call tools
                if message.tool_calls:
                    successful_calls = await self._handle_tool_calls(
                        message.tool_calls, agent, prompt, messages, tools_used
                    )
                    tool_calls_made += successful_calls
                else:
                    # No more tool calls - agent is done
                    output: Any = await self._get_final_output_with_structured_format(
                        agent=agent,
                        client=client,
                        model=model,
                        messages=messages,
                        has_structured_output=has_structured_output,
                        fallback_content=message.content or ""
                    )

                    tokens_used: int = response.usage.total_tokens if response.usage else 0
                    log(f"✅ {tokens_used} tokens", verbose_only=True)

                    result: Result = self._create_final_result(
                        output=output,
                        model=model,
                        tokens_used=tokens_used,
                        has_structured_output=has_structured_output,
                        tool_calls_made=tool_calls_made,
                        tools_used=tools_used
                    )

                    log(f"✅ Research complete ({tool_calls_made} tools)")
                    return result

            # If we hit max iterations, return what we have
            error(f"Max iterations reached for {agent.name}")
            return Result(output="Error: Max iterations reached")
        except json.JSONDecodeError as e:
            error(f"JSON parsing error for {agent.name}: {e}")
            return Result(output="Error: Invalid JSON response")
        except OpenAIError as e:
            error(f"OpenAI API error for {agent.name}: {e}")
            log(f"Request details: model={model}, tools={len(agent.tools)}", verbose_only=True)
            return Result(output="Error: API request failed")
        except ValueError as e:
            error(f"Value error for {agent.name}: {e}")
            return Result(output=f"Error: {e}")
        except Exception as e:
            error(f"Agent-of-agents error for {agent.name}: {e}")
            return Result(output=f"Error: {e}")

    # -----------------------------

    def _build_api_params_for_simple(self, model: str, messages: List[MessageDict], agent: Agent ) -> ApiParamsDict:
        """Build API parameters for simple (non-tool) requests."""
        api_params: ApiParamsDict = {
            "model": model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty
        }
        
        # Enrich with structured output config if needed
        response_format: Optional[Dict[str, Any]] = self._prepare_structured_output_config(agent, messages)
        if response_format is not None:
            api_params["response_format"] = response_format
        
        return api_params
    
    def _extract_response_content(self, response: Any) -> str:
        """Extract and validate content from OpenAI response."""
        raw_output: Optional[str] = response.choices[0].message.content
        if not raw_output:
            raise ValueError("OpenAI returned empty response")
        return raw_output
    
    def _process_simple_response(self, response: Any, agent: Agent, model: str, has_structured_output: bool ) -> Result:
        """Process response from simple API call and create Result."""
        raw_output: str = self._extract_response_content(response)
        output: Any = self._parse_structured_output(raw_output, agent, has_structured_output)
        
        tokens_used: int = response.usage.total_tokens if response.usage else 0
        log(f"✅ {tokens_used} tokens", verbose_only=True)
        
        return Result(
            output=output,
            model=model,
            tokens_used=tokens_used,
            is_structured=has_structured_output and isinstance(output, BaseModel)
        )

    def _build_initial_messages(self, agent: Agent, prompt: str) -> List[MessageDict]:
        """Build initial conversation messages for agent execution."""
        return [
            {"role": "system", "content": agent.instructions},
            {"role": "user", "content": prompt}
        ]
    
    def _build_api_params_for_tools(self, model: str, messages: List[MessageDict], functions: List[Dict[str, Any]]) -> ApiParamsDict:
        """Build API parameters for tool-enabled requests."""
        return {
            "model": model,
            "messages": messages,
            "tools": functions,
            "tool_choice": "auto",  # Let the model decide
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
    
    def _add_assistant_message(self, messages: List[MessageDict], assistant_message: Any) -> None:
        """Add assistant's message to the conversation."""
        tool_calls_data = None
        if hasattr(assistant_message, 'tool_calls') and assistant_message.tool_calls:
            tool_calls_data = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                } for tc in assistant_message.tool_calls
            ]
        
        messages.append({
            "role": "assistant",
            "content": assistant_message.content if hasattr(assistant_message, 'content') else None,
            "tool_calls": tool_calls_data
        })
    
    async def _execute_tool_call(self, tool_call: Any, agent: Agent, prompt: str, messages: List[MessageDict]) -> tuple[bool, str]:
        """
        Execute a single tool call.
        
        Args:
            tool_call: The tool call object from OpenAI
            agent: The agent with available tools
            prompt: Original prompt for fallback
            messages: Message list to append tool result to
        
        Returns:
            Tuple of (success: bool, tool_name: str)
        """
        tool_name: str = tool_call.function.name
        tool_args: Dict[str, Any] = json.loads(tool_call.function.arguments)
        
        log(f"  → {tool_name}", verbose_only=True)
        
        # Find the matching tool
        tool_func: Optional[Callable[..., Any]] = next(
            (t for t in agent.tools if getattr(t, 'name', t.__name__) == tool_name),
            None
        )
        
        if not tool_func:
            error(f"Tool {tool_name} not found")
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": f"Error: Tool {tool_name} not found"
            })
            return False, tool_name
        
        try:
            # Execute the tool
            tool_prompt: str = tool_args.get('prompt', prompt) if isinstance(tool_args, dict) else prompt
            
            tool_result: Any
            if inspect.iscoroutinefunction(tool_func):
                tool_result = await tool_func(tool_prompt)
            else:
                tool_result = tool_func(tool_prompt)
            
            # Add tool result to messages
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": str(tool_result) if tool_result else ""
            })
            return True, tool_name
            
        except Exception as e:
            error(f"Tool {tool_name} execution error: {str(e)}")
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": f"Error: {str(e)}"
            })
            return False, tool_name
    
    async def _handle_tool_calls(self, tool_calls: List[Any], agent: Agent, prompt: str, messages: List[MessageDict], tools_used: List[str] ) -> int:
        """
        Handle all tool calls from a message.
        
        Args:
            tool_calls: List of tool call objects
            agent: The agent with available tools
            prompt: Original prompt
            messages: Message list to append results to
            tools_used: List to track unique tools used
        
        Returns:
            Number of successful tool calls
        """
        successful_calls = 0
        for tool_call in tool_calls:
            success, tool_name = await self._execute_tool_call(tool_call, agent, prompt, messages)
            if success:
                successful_calls += 1
                if tool_name not in tools_used:
                    tools_used.append(tool_name)
        return successful_calls
    
    def _create_final_result( self, output: Any, model: str, tokens_used: int, has_structured_output: bool, tool_calls_made: int, tools_used: List[str]) -> Result:
        """Create the final Result object with all metadata."""
        result: Result = Result(
            output=output,
            model=model,
            tokens_used=tokens_used,
            is_structured=has_structured_output and isinstance(output, BaseModel)
        )
        result.tool_calls_made = tool_calls_made
        result.tools_used = tools_used
        return result

    def _prepare_structured_output_config(self, agent: Agent, messages: List[MessageDict] ) -> Optional[Dict[str, Any]]:
        """
        Prepare structured output configuration for API parameters.

        Args:
            agent: The agent with potential output_type
            messages: Message list to append structured output instruction to
            
        Returns:
            Optional response_format dict for API params, or None if not structured
        """
        if not hasattr(agent, 'output_type') or agent.output_type is None:
            return None

        messages.append({
            "role": "system",
            "content": f"Return your response as valid JSON matching this schema: {agent.output_type.__name__}"
        })
        
                # Get the Pydantic schema and ensure it's strict for OpenAI
        raw_schema: Dict[str, Any] = agent.output_type.model_json_schema()
        strict_schema: Dict[str, Any] = _ensure_strict_schema(raw_schema)
                
        return {
                    "type": "json_schema", 
                    "json_schema": {
                        "name": agent.output_type.__name__.lower(),
                        "schema": strict_schema,
                        "strict": True
                    }
                }
    
    def _parse_structured_output(self, raw_output: str, agent: Agent, has_structured_output: bool ) -> Any:
        """
        Parse structured output from raw API response.
        
        Args:
            raw_output: Raw text output from API
            agent: Agent with potential output_type
            has_structured_output: Whether to attempt structured parsing
            
        Returns:
            Parsed structured output or raw text
        """
        if not has_structured_output:
            return raw_output
        
        try:
            json_data: Dict[str, Any] = json.loads(raw_output)
            structured_output: BaseModel = agent.output_type(**json_data)
            return structured_output
        except (json.JSONDecodeError, ValueError) as e:
            log(f"⚠️  Parse error, using raw text: {e}", verbose_only=True)
            return raw_output
    
    async def _get_final_output_with_structured_format(self, agent: Agent,  client: AsyncOpenAI, model: str, messages: List[MessageDict], has_structured_output: bool, fallback_content: str ) -> Any:
        """
        Get final output with structured format if needed.
        
        Args:
            agent: Agent with potential output_type
            client: OpenAI client
            model: Model name
            messages: Conversation messages
            has_structured_output: Whether to use structured output
            fallback_content: Fallback content if structured output fails
            
        Returns:
            Parsed structured output or raw text
        """
        if not has_structured_output or not fallback_content:
            return fallback_content
        
        # Make one more call to get structured output
        final_messages: List[MessageDict] = messages.copy()
        response_format: Optional[Dict[str, Any]] = self._prepare_structured_output_config(agent, final_messages)
        
        if response_format is None:
            return fallback_content
        
        final_response = await client.chat.completions.create(
                model=model,
            messages=final_messages,
            response_format=response_format,
            max_tokens=self.max_tokens,
            temperature=self.temperature
        )
        
        final_content: Optional[str] = final_response.choices[0].message.content
        if not final_content:
            return fallback_content
        
        return self._parse_structured_output(final_content, agent, has_structured_output)

    def _convert_tools_to_openai_functions(self, tools: List[Callable[..., Any]]) -> List[Dict[str, Any]]:
        """Convert agent tools to OpenAI function definitions."""
        functions: List[Dict[str, Any]] = []
        for tool in tools:
            # Extract tool metadata
            tool_name: str = getattr(tool, 'name', tool.__name__)
            tool_description: str = getattr(tool, 'description', tool.__doc__ or f"Tool: {tool_name}")
            
            # Get function signature
            sig: inspect.Signature = inspect.signature(tool)
            properties: Dict[str, Dict[str, str]] = {}
            required: List[str] = []
            
            for param_name, param in sig.parameters.items():
                if param_name == 'self':
                    continue
                param_type: str = "string"  # Default to string
                if param.annotation != inspect.Parameter.empty:
                    if param.annotation == str:
                        param_type = "string"
                    elif param.annotation == int:
                        param_type = "integer"
                    elif param.annotation == bool:
                        param_type = "boolean"
                
                properties[param_name] = {
                    "type": param_type,
                    "description": f"Parameter: {param_name}"
                }
                if param.default == inspect.Parameter.empty:
                    required.append(param_name)
            
            function_def: Dict[str, Any] = {
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": tool_description,
                    "parameters": {
                        "type": "object",
                        "properties": properties,
                        "required": required,
                        "additionalProperties": False
                    }
                }
            }
            functions.append(function_def)
        
        return functions
    