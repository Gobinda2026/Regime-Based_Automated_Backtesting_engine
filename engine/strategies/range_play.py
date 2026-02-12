"""
Strategy 4: Range Play
Buy at bottom of lookback-day range
Sell at top of lookback-day range
"""

import pandas as pd
from .strategy_base import StrategyBase


class RangePlay(StrategyBase):
    """Range-bound Trading Strategy"""
    
    def validate_params(self):
        """Validate range parameters"""
        required_params = ['lookback']
        if 'lookback' not in self.params:
            raise ValueError("Missing required parameter: lookback")
        
        if self.params['lookback'] < 2:
            raise ValueError("lookback must be at least 2")
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate range trading signals"""
        if len(df) < self.params['lookback']:
            return pd.DataFrame()
        
        df = df.copy()
        
        # Calculate range boundaries
        df['range_high'] = df['High'].rolling(window=self.params['lookback'], min_periods=self.params['lookback']).max()
        df['range_low'] = df['Low'].rolling(window=self.params['lookback'], min_periods=self.params['lookback']).min()
        
        # Use 2% buffer for realistic execution
        df['buy_zone'] = df['range_low'] * 1.02  # Within 2% of bottom
        df['sell_zone'] = df['range_high'] * 0.98  # Within 2% of top
        
        df['signal'] = 0
        
        # Track position state
        in_position = False
        
        for i in range(len(df)):
            if pd.isna(df['range_low'].iloc[i]) or pd.isna(df['range_high'].iloc[i]):
                continue
                
            # Buy signal: Price near range bottom
            if not in_position and df['Close'].iloc[i] <= df['buy_zone'].iloc[i]:
                df.iloc[i, df.columns.get_loc('signal')] = 1  # Buy
                in_position = True
            # Sell signal: Price near range top
            elif in_position and df['Close'].iloc[i] >= df['sell_zone'].iloc[i]:
                df.iloc[i, df.columns.get_loc('signal')] = -1  # Exit
                in_position = False
        
        return df[df['signal'] != 0][['signal']]