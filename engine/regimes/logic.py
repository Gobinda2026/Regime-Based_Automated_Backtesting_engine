"""
Regime Detection Logic
No look-ahead bias - uses only historical data
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple


class detect_regime:
    """Market regime classifier"""
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, window: int) -> pd.Series:
        """Calculate Average True Range"""
        high = df["High"]
        low = df["Low"]
        close = df["Close"]
        
        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=window, min_periods=window).mean()
    
    @staticmethod
    def calculate_ma_slope(ma_series: pd.Series, window: int = 5) -> pd.Series:
        """Calculate MA slope using linear regression"""
        def slope(y):
            if len(y) < 2:
                return 0
            x = np.arange(len(y))
            return np.polyfit(x, y, 1)[0]
        
        return ma_series.rolling(window=window, min_periods=2).apply(slope)
    
    @staticmethod
    def calculate_indicators(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
        """Pre-calculate all indicators needed for regime detection"""
        df = df.copy()
        
      
        df['MA50'] = df['Close'].rolling(window=config['trend_ma'], min_periods=config['trend_ma']).mean()
        
        
        df['ATR'] = detect_regime.calculate_atr(df, config['atr_window'])
        df['ATR_pct'] = (df['ATR'] / df['Close'] * 100)
        
        
        df['MA50_slope'] = detect_regime.calculate_ma_slope(df['MA50'], window=5)
        
        return df
    
    @staticmethod
    def classify(df: pd.DataFrame, config: Dict) -> str:
        """
        Detect market regime using data up to current point
        Returns: 'trend', 'range', 'volatile', 'low_vol'
        """
        if len(df) < max(config['trend_ma'], config['atr_window'], config['lookback_vol']):
            return 'range'  
        
        df = df.copy()
        latest = df.iloc[-1]
        
    
        atr_values = df['ATR_pct'].dropna()
        if len(atr_values) > 20:
            
            atr_rank = (atr_values <= latest['ATR_pct']).sum() / len(atr_values)
        else:
            atr_rank = 0.5
        
        
        if atr_rank >= 0.7:
            return 'volatile'
        if atr_rank <= 0.3:
            return 'low_vol'
        
      
        price_above_ma = latest['Close'] > latest['MA50'] if pd.notna(latest['MA50']) else False
        ma_slope = abs(latest['MA50_slope']) if pd.notna(latest['MA50_slope']) else 0
        slope_threshold = config.get('slope_threshold', 0.01)
        
        if price_above_ma or ma_slope > slope_threshold:
            return 'trend'
        
       
        return 'range'