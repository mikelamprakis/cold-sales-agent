"""Model classes for guardrail functionality."""


class GuardrailFunctionOutput:
    """Output from a guardrail function.
    
    Attributes:
        output_info: Dictionary with guardrail check results
        tripwire_triggered: Whether any guardrail was triggered
    """
    
    def __init__(self, output_info=None, tripwire_triggered=False):
        """Initialize guardrail function output.
        
        Args:
            output_info: Dictionary with guardrail check results (default: empty dict)
            tripwire_triggered: Whether any guardrail was triggered (default: False)
        """
        self.output_info = output_info or {}
        self.tripwire_triggered = tripwire_triggered

