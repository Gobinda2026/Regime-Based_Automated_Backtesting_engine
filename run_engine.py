
import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import importlib
from typing import Dict, Any


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('outputs/engine.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DataValidator:
    """Validate OHLCV data and generate reports"""
    
    @staticmethod
    def validate_data(df: pd.DataFrame) -> str:
        """Generate validation report"""
        report = []
        report.append("=" * 60)
        report.append("OHLCV DATA VALIDATION REPORT")
        report.append("=" * 60)
        report.append(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"\n1. DATASET OVERVIEW")
        report.append(f"   - Date Range: {df.index[0]} to {df.index[-1]}")
        report.append(f"   - Total Days: {len(df)}")
        report.append(f"   - Columns: {', '.join(df.columns)}")
        
        report.append(f"\n2. MISSING VALUES")
        for col in df.columns:
            missing = df[col].isnull().sum()
            report.append(f"   - {col}: {missing} ({missing/len(df)*100:.1f}%)")
        
        report.append(f"\n3. PRICE VALIDATION")
        report.append(f"   - High < Low violations: {(df['High'] < df['Low']).sum()}")
        report.append(f"   - Open outside [Low, High]: {((df['Open'] < df['Low']) | (df['Open'] > df['High'])).sum()}")
        report.append(f"   - Close outside [Low, High]: {((df['Close'] < df['Low']) | (df['Close'] > df['High'])).sum()}")
        
        report.append(f"\n4. STATISTICS")
        report.append(f"   - Close Price: ${df['Close'].mean():.2f} ± ${df['Close'].std():.2f}")
        report.append(f"   - Volume: {df['Volume'].mean():.0f} ± {df['Volume'].std():.0f}")
        
        return "\n".join(report)


class StrategyLoader:
    """Dynamically load strategy classes"""
    
    @staticmethod
    def load_strategy(strategy_name: str):
        """Load strategy class by name"""
        try:
            module = importlib.import_module(f"engine.strategies.{strategy_name}")
           
            class_name = ''.join(word.capitalize() for word in strategy_name.split('_'))
            return getattr(module, class_name)
        except (ImportError, AttributeError) as e:
            logger.error(f"Failed to load strategy {strategy_name}: {e}")
            raise


class BacktestEngine:
    """Main backtesting engine"""
    
   
    REGIME_STRATEGY_MAP = {
        "trend": "trend_following",
        "range": "range_play",
        "volatile": "volatility_breakout",
        "low_vol": "mean_reversion"
    }
    
    def __init__(self, config_path: str):
        """Initialize engine with configuration"""
        with open(config_path) as f:
            self.config = json.load(f)
        
        self.df = None
        self.trades = []
        self.equity = self.config['start_equity']
        
    def load_data(self):
        """Load and validate OHLCV data"""
        logger.info(f"Loading data from {self.config['data_file']}")
        
        self.df = pd.read_csv(self.config["data_file"])
        self.df["Date"] = pd.to_datetime(self.df["Date"])
        self.df.set_index("Date", inplace=True)
        
       
        self.df.sort_index(inplace=True)
        
        
        report = DataValidator.validate_data(self.df)
        Path("outputs").mkdir(exist_ok=True)
        with open("outputs/validation_report.txt", "w") as f:
            f.write(report)
        
        logger.info(f"Loaded {len(self.df)} rows of data")
        logger.info(f"Date range: {self.df.index[0]} to {self.df.index[-1]}")
        
    def run(self):
        """Execute backtest"""
        from engine.regimes.logic import detect_regime
        
        logger.info("Starting backtest...")
        
       
        self.df = detect_regime.calculate_indicators(self.df, self.config["regime_classifier"])
        
        
        min_bars = max(
            self.config["regime_classifier"]["trend_ma"],
            self.config["regime_classifier"]["atr_window"],
            max([s["params"].get("slow_ma", 0) for s in self.config["strategies"].values() if s["enabled"]])
        )
        
        
        position = None
        
       
        for i in range(min_bars, len(self.df)):
            today_idx = i
            today_date = self.df.index[today_idx]
            today_open = self.df.iloc[today_idx]["Open"]
            
           
            data_up_to_yesterday = self.df.iloc[:today_idx].copy()
            
           
            regime = detect_regime.classify(data_up_to_yesterday, self.config["regime_classifier"])
            
            
            strategy_name = self.REGIME_STRATEGY_MAP[regime]
            strategy_config = self.config["strategies"][strategy_name]
            
            if not strategy_config["enabled"]:
                continue
                
          
            StrategyClass = StrategyLoader.load_strategy(strategy_name)
            strategy = StrategyClass(strategy_config["params"])
            
            
            signals_df = strategy.generate_signals(data_up_to_yesterday)
            
            
            signal = 0
            if not signals_df.empty:
                signal = signals_df.iloc[-1]["signal"]
            
           
            if position is None and signal == 1:
                
                position = {
                    "entry_dt": today_date,
                    "entry_price": today_open,
                    "qty": 1,
                    "side": "BUY",
                    "strategy_used": strategy_config["logic_id"],
                    "regime": regime,
                    "entry_idx": today_idx
                }
                logger.debug(f"{today_date}: BUY signal from {strategy_config['logic_id']} at {today_open:.2f}")
                
            elif position is None and signal == -1:
                
                position = {
                    "entry_dt": today_date,
                    "entry_price": today_open,
                    "qty": 1,
                    "side": "SELL",
                    "strategy_used": strategy_config["logic_id"],
                    "regime": regime,
                    "entry_idx": today_idx
                }
                logger.debug(f"{today_date}: SELL signal from {strategy_config['logic_id']} at {today_open:.2f}")
                
            elif position is not None and signal == 0:
               
                exit_price = today_open
                
                
                if position["side"] == "BUY":
                    pnl = (exit_price - position["entry_price"]) * position["qty"]
                else:  # SELL
                    pnl = (position["entry_price"] - exit_price) * position["qty"]
                
               
                self.trades.append({
                    "entry_dt": position["entry_dt"],
                    "entry_price": position["entry_price"],
                    "qty": position["qty"],
                    "side": position["side"],
                    "strategy_used": position["strategy_used"],
                    "regime": position["regime"],
                    "exit_dt": today_date,
                    "exit_price": exit_price,
                    "pnl": pnl,
                    "bars_held": today_idx - position["entry_idx"]
                })
                
                self.equity += pnl
                position = None
                logger.debug(f"{today_date}: EXIT at {exit_price:.2f}, PnL: {pnl:.2f}")
        
        
        if position is not None:
            exit_price = self.df.iloc[-1]["Close"]
            exit_date = self.df.index[-1]
            
            if position["side"] == "BUY":
                pnl = (exit_price - position["entry_price"]) * position["qty"]
            else:
                pnl = (position["entry_price"] - exit_price) * position["qty"]
            
            self.trades.append({
                **position,
                "exit_dt": exit_date,
                "exit_price": exit_price,
                "pnl": pnl,
                "bars_held": len(self.df) - 1 - position["entry_idx"]
            })
            
            self.equity += pnl
        
        logger.info(f"Backtest complete. Generated {len(self.trades)} trades.")
        logger.info(f"Final equity: ${self.equity:.2f}")
        
    def export_results(self):
        """Export trades to Excel with summary statistics"""
        if not self.trades:
            logger.warning("No trades to export")
            return
            
        trades_df = pd.DataFrame(self.trades)
        trades_df = trades_df.sort_values("entry_dt")
        
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df["pnl"] > 0])
        losing_trades = len(trades_df[trades_df["pnl"] < 0])
        
        summary = {
            "Metric": [
                "Total Trades",
                "Winning Trades",
                "Losing Trades",
                "Win Rate (%)",
                "Total PnL ($)",
                "Average PnL ($)",
                "Max Win ($)",
                "Max Loss ($)",
                "Final Equity ($)",
                "Return (%)"
            ],
            "Value": [
                total_trades,
                winning_trades,
                losing_trades,
                (winning_trades / total_trades * 100) if total_trades > 0 else 0,
                trades_df["pnl"].sum(),
                trades_df["pnl"].mean(),
                trades_df["pnl"].max(),
                trades_df["pnl"].min(),
                self.equity,
                ((self.equity - self.config['start_equity']) / self.config['start_equity'] * 100)
            ]
        }
       
        Path("outputs").mkdir(exist_ok=True)
        with pd.ExcelWriter("outputs/orders.xlsx", engine="openpyxl") as writer:
            trades_df.to_excel(writer, sheet_name="Trades", index=False)
            pd.DataFrame(summary).to_excel(writer, sheet_name="Summary", index=False)
           
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 30)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        logger.info("Results exported to outputs/orders.xlsx")


def main():
    parser = argparse.ArgumentParser(description="Quant Regime-Based Backtesting Engine")
    parser.add_argument("--config", required=True, help="Path to configuration file")
    args = parser.parse_args()
    
    try:
        
        Path("outputs").mkdir(exist_ok=True)
        
   
        engine = BacktestEngine(args.config)
        engine.load_data()
        engine.run()
        engine.export_results()
        
        print("\n" + "="*60)
        print("✅ BACKTEST COMPLETED SUCCESSFULLY")
        print("="*60)
        print(f"📊 Trades: outputs/orders.xlsx")
        print(f"📈 Validation: outputs/validation_report.txt")
        print(f"📝 Log: outputs/engine.log")
        print("="*60)
        
    except Exception as e:
        logger.error(f"Backtest failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()