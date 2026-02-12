"""
Strategy 1: Trend Following (MA Crossover)
Buy when fast MA crosses above slow MA
Sell when fast MA crosses below slow MA
"""

import pandas as pd
from .strategy_base import StrategyBase


class TrendFollowing(StrategyBase):
    """Moving Average Crossover Trend Following Strategy"""
    
    def validate_params(self):
        """Validate MA crossover parameters"""
        required_params = ['fast_ma', 'slow_ma']
        for param in required_params:
            if param not in self.params:
                raise ValueError(f"Missing required parameter: {param}")
        
        if self.params['fast_ma'] >= self.params['slow_ma']:
            raise ValueError("fast_ma must be less than slow_ma")
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate moving averages"""
        df = df.copy()
        df['MA_fast'] = df['Close'].rolling(window=self.params['fast_ma'], min_periods=self.params['fast_ma']).mean()
        df['MA_slow'] = df['Close'].rolling(window=self.params['slow_ma'], min_periods=self.params['slow_ma']).mean()
        return df
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate buy/sell signals based on MA crossover"""
        if len(df) < self.params['slow_ma']:
            return pd.DataFrame()
        
        df = self.calculate_indicators(df)
        df['signal'] = 0
        
        # Track position state to avoid multiple signals
        in_position = False
        
        for i in range(len(df)):
            if pd.isna(df['MA_fast'].iloc[i]) or pd.isna(df['MA_slow'].iloc[i]):
                continue
                
            # Bullish crossover
            if not in_position and df['MA_fast'].iloc[i] > df['MA_slow'].iloc[i]:
                df.iloc[i, df.columns.get_loc('signal')] = 1  # Buy
                in_position = True
            # Bearish crossover
            elif in_position and df['MA_fast'].iloc[i] < df['MA_slow'].iloc[i]:
                df.iloc[i, df.columns.get_loc('signal')] = -1  # Sell/Exit
                in_position = False
        
        # Return only rows with signals
        return df[df['signal'] != 0][['signal']]