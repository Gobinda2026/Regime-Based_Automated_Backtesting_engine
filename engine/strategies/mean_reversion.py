"""
Strategy 2: Mean Reversion (RSI)
Long when RSI < buy threshold
Exit when RSI > sell threshold
"""

import pandas as pd
import numpy as np
from .strategy_base import StrategyBase


class MeanReversion(StrategyBase):
    """RSI-based Mean Reversion Strategy"""
    
    def validate_params(self):
        """Validate RSI parameters"""
        required_params = ['rsi_window', 'rsi_buy', 'rsi_sell']
        for param in required_params:
            if param not in self.params:
                raise ValueError(f"Missing required parameter: {param}")
        
        if self.params['rsi_buy'] >= self.params['rsi_sell']:
            raise ValueError("rsi_buy must be less than rsi_sell")
        
        if not 0 <= self.params['rsi_buy'] <= 100:
            raise ValueError("rsi_buy must be between 0 and 100")
            
        if not 0 <= self.params['rsi_sell'] <= 100:
            raise ValueError("rsi_sell must be between 0 and 100")
    
    def calculate_rsi(self, prices: pd.Series, window: int) -> pd.Series:
        """Calculate RSI indicator"""
        delta = prices.diff()
        
        # Separate gains and losses
        gain = delta.clip(lower=0)
        loss = (-delta).clip(lower=0)
        
        # Calculate average gain and loss
        avg_gain = gain.rolling(window=window, min_periods=window).mean()
        avg_loss = loss.rolling(window=window, min_periods=window).mean()
        
        # Calculate RS and RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate mean reversion signals based on RSI"""
        if len(df) < self.params['rsi_window']:
            return pd.DataFrame()
        
        df = df.copy()
        
        # Calculate RSI
        df['RSI'] = self.calculate_rsi(df['Close'], self.params['rsi_window'])
        df['signal'] = 0
        
        # Track position state
        in_position = False
        
        for i in range(len(df)):
            if pd.isna(df['RSI'].iloc[i]):
                continue
                
            # Entry: RSI below buy threshold
            if not in_position and df['RSI'].iloc[i] < self.params['rsi_buy']:
                df.iloc[i, df.columns.get_loc('signal')] = 1  # Buy
                in_position = True
            # Exit: RSI above sell threshold
            elif in_position and df['RSI'].iloc[i] > self.params['rsi_sell']:
                df.iloc[i, df.columns.get_loc('signal')] = -1  # Exit
                in_position = False
        
        return df[df['signal'] != 0][['signal']]