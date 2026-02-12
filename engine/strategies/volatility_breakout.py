"""
Strategy 3: Volatility Breakout
Buy when price breaks above previous high + ATR * multiplier
Sell when price breaks below previous low - ATR * multiplier
"""

import pandas as pd
import numpy as np
from .strategy_base import StrategyBase


class VolatilityBreakout(StrategyBase):
    """Volatility-based Breakout Strategy"""
    
    def validate_params(self):
        """Validate breakout parameters"""
        required_params = ['atr_window', 'multiplier']
        for param in required_params:
            if param not in self.params:
                raise ValueError(f"Missing required parameter: {param}")
        
        if self.params['multiplier'] <= 0:
            raise ValueError("multiplier must be positive")
    
    def calculate_atr(self, df: pd.DataFrame, window: int) -> pd.Series:
        """Calculate Average True Range"""
        high = df['High']
        low = df['Low']
        close = df['Close']
        
        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=window, min_periods=window).mean()
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate breakout signals"""
        if len(df) < self.params['atr_window'] + 1:
            return pd.DataFrame()
        
        df = df.copy()
        
        # Calculate ATR
        df['ATR'] = self.calculate_atr(df, self.params['atr_window'])
        
        # Calculate breakout levels (using previous day's data)
        df['buy_level'] = df['High'].shift(1) + (df['ATR'] * self.params['multiplier'])
        df['sell_level'] = df['Low'].shift(1) - (df['ATR'] * self.params['multiplier'])
        
        df['signal'] = 0
        
        # Track position state
        in_position = False
        
        for i in range(len(df)):
            if pd.isna(df['buy_level'].iloc[i]) or pd.isna(df['sell_level'].iloc[i]):
                continue
                
            # Buy signal: Price breaks above buy_level
            if not in_position and df['High'].iloc[i] > df['buy_level'].iloc[i]:
                df.iloc[i, df.columns.get_loc('signal')] = 1  # Buy
                in_position = True
            # Sell signal: Price breaks below sell_level
            elif in_position and df['Low'].iloc[i] < df['sell_level'].iloc[i]:
                df.iloc[i, df.columns.get_loc('signal')] = -1  # Exit
                in_position = False
        
        return df[df['signal'] != 0][['signal']]