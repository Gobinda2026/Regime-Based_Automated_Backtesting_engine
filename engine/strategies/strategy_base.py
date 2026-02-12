"""
Abstract base class for all trading strategies
"""

from abc import ABC, abstractmethod
import pandas as pd
from typing import Dict


class StrategyBase(ABC):
    """Abstract strategy class that all strategies must inherit from"""
    
    def __init__(self, params: Dict):
        """
        Initialize strategy with parameters from config
        Args:
            params: Dictionary of strategy parameters from JSON config
        """
        self.params = params
        self.validate_params()
    
    @abstractmethod
    def validate_params(self):
        """Validate strategy parameters"""
        pass
    
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals
        Args:
            df: OHLCV DataFrame
        Returns:
            DataFrame with 'signal' column: 1 (buy), -1 (sell), 0 (exit)
        """
        pass
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate strategy-specific indicators (override if needed)"""
        return df.copy()