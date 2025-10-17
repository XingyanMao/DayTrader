import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import sqlite3
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
import uuid

# 数据类定义
@dataclass
class TradingScenario:
    scenario_name: str = "默认计划"
    condition: str = ""  # 触发条件
    plan_entry: float = 0.0
    plan_stop_loss: float = 0.0  
    plan_target: float = 0.0
    plan_shares: int = 0
    probability: float = 0.0  # 发生概率估计

@dataclass
class RiskSettings:
    daily_max_loss: float = -100.0
    trade_max_risk: float = -50.0
    max_consecutive_losses: int = 3
    watchlist_size: int = 5
    min_stock_price: float = 1.0
    max_stock_price: float = 20.0
    locked_until: Optional[str] = None
    account_balance: float = 10000.0
    trading_rules: str = ""  # 新增交易规则
    trading_insights: str = ""  # 新增交易感悟
    show_rules_in_sidebar: bool = True  # 是否在侧边栏显示规则
    language: str = "zh"  # 语言设置

@dataclass
class StockAnalysis:
    symbol: str = ""
    gap: float = 0.0
    relative_volume: str = ""
    float_size: str = ""
    news_catalyst: str = ""
    support1: float = 0.0
    support2: float = 0.0
    resistance1: float = 0.0
    resistance2: float = 0.0
    prev_close: float = 0.0
    vwap: float = 0.0
    plan_entry: float = 0.0
    plan_stop_loss: float = 0.0
    plan_target: float = 0.0
    plan_shares: int = 0
    trading_scenarios: List[TradingScenario] = None  # 多情景交易计划
    active_scenario_index: int = 0  # 当前激活的场景
    
    def __post_init__(self):
        if self.trading_scenarios is None:
            self.trading_scenarios = [TradingScenario()]

@dataclass
class TradePsychology:
    # 心理状态评分 (1-10分)
    discipline_score: int = 5        # 纪律性
    emotion_control_score: int = 5   # 情绪控制
    confidence_score: int = 5        # 自信心
    patience_score: int = 5          # 耐心度
    
    # 心理标签 (多选)
    psychological_tags: List[str] = None
    
    # 心理笔记
    pre_trade_mindset: str = ""      # 交易前心态
    during_trade_emotions: str = ""  # 交易中情绪变化
    post_trade_reflection: str = ""  # 交易后反思
    
    def __post_init__(self):
        if self.psychological_tags is None:
            self.psychological_tags = []

@dataclass
class Trade:
    id: str = ""
    symbol: str = ""
    direction: str = "L"
    entry_price: float = 0.0
    exit_price: float = 0.0
    shares: int = 0
    stop_loss: float = 0.0
    pnl: float = 0.0
    is_win: bool = False
    timestamp: str = ""
    status: str = "open"
    date: str = ""
    strategy_tags: List[str] = None
    trade_notes: str = ""
    used_scenario: str = ""  # 使用的交易情景
    psychology: TradePsychology = None  # 新增心理分析
    
    def __post_init__(self):
        if self.strategy_tags is None:
            self.strategy_tags = []
        if self.psychology is None:
            self.psychology = TradePsychology()  # 确保总是有默认值

@dataclass
class TradingDay:
    date: str = ""
    market_sentiment: Dict = None
    watchlist: List[StockAnalysis] = None
    trades: List[Trade] = None
    daily_pnl: float = 0.0
    consecutive_losses: int = 0
    review_notes: str = ""
    pre_market_checklist: Dict = None
    
    def __post_init__(self):
        if self.market_sentiment is None:
            self.market_sentiment = {}
        if self.watchlist is None:
            self.watchlist = []
        if self.trades is None:
            self.trades = []
        if self.pre_market_checklist is None:
            self.pre_market_checklist = {
                "data_feed_checked": False,
                "internet_stable": False,
                "trading_platform_ready": False,
                "risk_limits_reviewed": False,
                "watchlist_prepared": False
            }

class TradingDatabase:
    def __init__(self):
        self.db_path = "trading_data.db"
        self.init_database()
    
    def init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 设置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                settings_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 交易日记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trading_days (
                date TEXT PRIMARY KEY,
                market_sentiment TEXT,
                daily_pnl REAL,
                consecutive_losses INTEGER,
                review_notes TEXT,
                pre_market_checklist TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 观察池表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trading_date TEXT,
                symbol TEXT,
                analysis_data TEXT,
                FOREIGN KEY (trading_date) REFERENCES trading_days (date)
            )
        ''')
        
        # 交易记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id TEXT PRIMARY KEY,
                trading_date TEXT,
                symbol TEXT,
                direction TEXT,
                entry_price REAL,
                exit_price REAL,
                shares INTEGER,
                stop_loss REAL,
                pnl REAL,
                is_win BOOLEAN,
                timestamp TEXT,
                status TEXT,
                strategy_tags TEXT,
                trade_notes TEXT,
                psychology_data TEXT,
                used_scenario TEXT,
                FOREIGN KEY (trading_date) REFERENCES trading_days (date)
            )
        ''')
        
        conn.commit()
        conn.close()

    def save_risk_settings(self, settings: RiskSettings):
        """保存设置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM risk_settings')
        cursor.execute(
            'INSERT INTO risk_settings (settings_data) VALUES (?)',
            (json.dumps(asdict(settings)),)
        )
        
        conn.commit()
        conn.close()
    
    def load_risk_settings(self) -> Optional[RiskSettings]:
        """加载设置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT settings_data FROM risk_settings ORDER BY id DESC LIMIT 1')
        result = cursor.fetchone()
        conn.close()
        
        if result:
            data = json.loads(result[0])
            return RiskSettings(**data)
        return None

    def save_trading_day(self, trading_day: TradingDay):
        """保存交易日记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 保存交易日基本信息
        cursor.execute('''
            INSERT OR REPLACE INTO trading_days 
            (date, market_sentiment, daily_pnl, consecutive_losses, review_notes, pre_market_checklist)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            trading_day.date,
            json.dumps(trading_day.market_sentiment),
            trading_day.daily_pnl,
            trading_day.consecutive_losses,
            trading_day.review_notes,
            json.dumps(trading_day.pre_market_checklist)
        ))
        
        # 保存观察池
        cursor.execute('DELETE FROM watchlist WHERE trading_date = ?', (trading_day.date,))
        for stock in trading_day.watchlist:
            stock_dict = asdict(stock)
            # 处理trading_scenarios序列化
            stock_dict['trading_scenarios'] = [asdict(scenario) for scenario in stock.trading_scenarios]
            cursor.execute(
                'INSERT INTO watchlist (trading_date, symbol, analysis_data) VALUES (?, ?, ?)',
                (trading_day.date, stock.symbol, json.dumps(stock_dict))
            )
        
        # 保存交易记录
        cursor.execute('DELETE FROM trades WHERE trading_date = ?', (trading_day.date,))
        for trade in trading_day.trades:
            cursor.execute('''
                INSERT INTO trades 
                (id, trading_date, symbol, direction, entry_price, exit_price, shares, stop_loss, pnl, is_win, timestamp, status, strategy_tags, trade_notes, used_scenario)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trade.id,
                trading_day.date,
                trade.symbol,
                trade.direction,
                trade.entry_price,
                trade.exit_price,
                trade.shares,
                trade.stop_loss,
                trade.pnl,
                trade.is_win,
                trade.timestamp,
                trade.status,
                json.dumps(trade.strategy_tags),
                trade.trade_notes,
                trade.used_scenario
            ))
        
        conn.commit()
        conn.close()

    def load_trading_day(self, date: str) -> Optional[TradingDay]:
        """加载指定日期的交易数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 加载交易日基本信息
        cursor.execute('SELECT * FROM trading_days WHERE date = ?', (date,))
        day_data = cursor.fetchone()
        
        if not day_data:
            conn.close()
            return None
        
        try:
            trading_day = TradingDay(
                date=day_data[0],
                market_sentiment=json.loads(day_data[1]) if day_data[1] else {},
                daily_pnl=day_data[2] if len(day_data) > 2 else 0.0,
                consecutive_losses=day_data[3] if len(day_data) > 3 else 0,
                review_notes=day_data[4] or "" if len(day_data) > 4 else "",
                pre_market_checklist=json.loads(day_data[5]) if len(day_data) > 5 and day_data[5] else {}
            )
        except (IndexError, json.JSONDecodeError):
            conn.close()
            return TradingDay(date=date)
        
        # 加载观察池
        cursor.execute('SELECT analysis_data FROM watchlist WHERE trading_date = ?', (date,))
        watchlist_rows = cursor.fetchall()
        watchlist_data = []
        for row in watchlist_rows:
            try:
                if row[0]:
                    data = json.loads(row[0])
                    # 处理trading_scenarios反序列化
                    if 'trading_scenarios' in data:
                        scenarios_data = data.pop('trading_scenarios')
                        data['trading_scenarios'] = [TradingScenario(**scenario) for scenario in scenarios_data]
                    watchlist_data.append(data)
            except (json.JSONDecodeError, TypeError):
                continue
        
        # 加载交易记录
        cursor.execute('SELECT * FROM trades WHERE trading_date = ?', (date,))
        trades_data = []
        for row in cursor.fetchall():
            try:
                trade_dict = {
                    'id': row[0] if len(row) > 0 else str(uuid.uuid4()),
                    'symbol': row[2] if len(row) > 2 else "",
                    'direction': row[3] if len(row) > 3 else "L",
                    'entry_price': row[4] if len(row) > 4 else 0.0,
                    'exit_price': row[5] if len(row) > 5 else 0.0,
                    'shares': row[6] if len(row) > 6 else 0,
                    'stop_loss': row[7] if len(row) > 7 else 0.0,
                    'pnl': row[8] if len(row) > 8 else 0.0,
                    'is_win': bool(row[9]) if len(row) > 9 else False,
                    'timestamp': row[10] if len(row) > 10 else "",
                    'status': row[11] if len(row) > 11 else "closed",
                    'date': row[1] if len(row) > 1 else date,
                    'strategy_tags': json.loads(row[12]) if len(row) > 12 and row[12] else [],
                    'trade_notes': row[13] or "" if len(row) > 13 else "",
                    'used_scenario': row[14] or "" if len(row) > 14 else "",
                    'psychology': TradePsychology()
                }

                if len(row) > 15 and row[15]:
                    try:
                        psychology_data = json.loads(row[15])
                        trade_dict['psychology'] = TradePsychology(**psychology_data)
                    except (json.JSONDecodeError, TypeError):
                        # 如果数据格式错误，保持默认值
                        pass

                trades_data.append(trade_dict)
            except (IndexError, json.JSONDecodeError):
                continue
        
        conn.close()
        
        # 重建对象
        trading_day.watchlist = [StockAnalysis(**data) for data in watchlist_data]
        trading_day.trades = [Trade(**data) for data in trades_data]
        
        return trading_day

    def get_trading_stats(self) -> Dict:
        """获取交易统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_days,
                COALESCE(SUM(daily_pnl), 0) as total_pnl,
                COALESCE(AVG(daily_pnl), 0) as avg_daily_pnl
            FROM trading_days
        ''')
        stats_row = cursor.fetchone()
        stats = stats_row if stats_row else (0, 0, 0)
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_trades,
                COALESCE(SUM(CASE WHEN is_win THEN 1 ELSE 0 END), 0) as winning_trades,
                COALESCE(AVG(pnl), 0) as avg_pnl_per_trade
            FROM trades 
            WHERE status = 'closed'
        ''')
        trade_stats_row = cursor.fetchone()
        trade_stats = trade_stats_row if trade_stats_row else (0, 0, 0)
        
        conn.close()
        
        return {
            'total_days': stats[0],
            'total_pnl': stats[1],
            'avg_daily_pnl': stats[2],
            'total_trades': trade_stats[0],
            'winning_trades': trade_stats[1],
            'avg_pnl_per_trade': trade_stats[2]
        }

    def get_all_trading_dates(self) -> List[str]:
        """获取所有有交易记录的日期"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT date FROM trading_days ORDER BY date DESC')
        dates = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        return dates

class TradeGuardianUI:
    def __init__(self):
        self.db = TradingDatabase()
        self.current_date = self.get_trading_date()
        self.strategy_tags = [
            "突破交易", "回调买入", "趋势跟踪", "反转交易", 
            "缺口交易", "动量交易", "均值回归", "事件驱动"
        ]

        self.csv_template = {'columns': ['symbol', 'prev_close', 'gap', 'relative_volume', 'float_size', 'news_catalyst', 'support1', 'support2', 'resistance1', 'resistance2',
                   'plan_entry', 'plan_stop_loss', 'plan_target', 'plan_shares'],'example': ['AAPL', 150.0, 2.5, '>3x', '<10M', 'NEW', 148.0, 145.0, 152.0, 155.0, 151.0, 149.0, 156.0, 100]}

        # 心理分析标签库
        self.psychological_tags = [
            # 情绪相关
            "恐惧贪婪", "过度自信", "怀疑犹豫", "兴奋冲动", "焦虑紧张", "麻木冷漠",
            # 行为相关  
            "报复交易", "害怕错过(FOMO)", "过早止盈", "止损犹豫", "过度交易",
            "抗单死扛", "随意开仓", "计划外操作", "仓位过重", "频繁操作",
            # 认知相关
            "确认偏误", "近期偏好", "锚定效应", "损失厌恶", "结果导向",
            # 纪律相关
            "未按计划", "忘记止损", "临时改变", "冲动决策", "缺乏耐心"
        ]

        # 多语言支持
        self.translations = {
            "zh": {
                "app_title": "🎯 TradeGuardian",
                "pre_market": "🌅 盘前准备",
                "in_market": "📈 盘中交易",
                "post_market": "📊 盘后复盘",
                "today_trading": "🏠 今日交易",
                "historical_review": "📊 历史复盘",
                "settings": "⚙️ 设置",
                "daily_pnl": "当日盈亏",
                "consecutive_losses": "连续亏损",
                "account_balance": "初始金额",
                "trading_locked": "🔒 交易锁定",
                "risk_limits_reached": "已达到风险限额，禁止开新仓"
            },
            "en": {
                "app_title": "🎯 TradeGuardian",
                "pre_market": "🌅 Pre-Market",
                "in_market": "📈 In-Market",
                "post_market": "📊 Post-Market",
                "today_trading": "🏠 Today's Trading",
                "historical_review": "📊 Historical Review",
                "settings": "⚙️ Settings",
                "daily_pnl": "Daily P&L",
                "consecutive_losses": "Consecutive Losses",
                "account_balance": "Account Balance",
                "trading_locked": "🔒 Trading Locked",
                "risk_limits_reached": "Risk limits reached, no new positions allowed"
            }
        }
        self.initialize_session_state()
    
    def get_trading_date(self):
        """智能获取交易日（考虑美股时间）"""
        now = datetime.now()
        # 假设当前是美东时间（实际使用时可能需要时区转换）
        # 美股交易日逻辑：美东时间前一天16:00到当天16:00为一个交易日
        if now.hour < 16:  # 16点前，还是同一个交易日
            return now.strftime("%Y-%m-%d")
        else:  # 16点后，进入下一个交易日
            next_day = now + timedelta(days=1)
            return next_day.strftime("%Y-%m-%d")
    
    def t(self, key: str) -> str:
        """多语言翻译"""
        lang = st.session_state.risk_settings.language
        return self.translations[lang].get(key, key)
    
    def initialize_session_state(self):
        if 'risk_settings' not in st.session_state:
            st.session_state.risk_settings = self.db.load_risk_settings() or RiskSettings()
        
        if 'current_trading_day' not in st.session_state:
            today_data = self.db.load_trading_day(self.current_date)
            if today_data:
                st.session_state.current_trading_day = today_data
                # 智能判断当前阶段
                if today_data.review_notes:
                    st.session_state.current_stage = "post_market"
                elif today_data.trades:
                    st.session_state.current_stage = "in_market"
                else:
                    st.session_state.current_stage = "pre_market"
            else:
                st.session_state.current_trading_day = TradingDay(date=self.current_date)
                st.session_state.current_stage = "pre_market"
        
        if 'watchlist_forms' not in st.session_state:
        # 先尝试加载自动保存的数据
            if not self.load_autosaved_watchlist():
                # 如果没有自动保存的数据，才初始化空数组
                watchlist_size = st.session_state.risk_settings.watchlist_size
                st.session_state.watchlist_forms = [{} for _ in range(watchlist_size)]
        
        if 'form_submitted' not in st.session_state:
            st.session_state.form_submitted = False

    def calculate_trade_risk(self, direction: str, entry_price: float, stop_loss: float, shares: int) -> Dict:
        """计算交易风险"""
        if direction == "L":
            risk_per_share = entry_price - stop_loss
        else:  # Short
            risk_per_share = stop_loss - entry_price
        
        total_risk = risk_per_share * shares
        risk_settings = st.session_state.risk_settings
        
        risk_ratio = abs(total_risk) / abs(risk_settings.trade_max_risk) if risk_settings.trade_max_risk != 0 else 0
        daily_risk_ratio = abs(total_risk) / abs(risk_settings.daily_max_loss) if risk_settings.daily_max_loss != 0 else 0
        
        return {
            'risk_per_share': risk_per_share,
            'total_risk': total_risk,
            'risk_ratio': risk_ratio,
            'daily_risk_ratio': daily_risk_ratio,
            'is_over_risk': risk_ratio > 1.0
        }

    def calculate_recommended_shares(self, direction: str, entry_price: float, stop_loss: float) -> int:
        """计算推荐股数"""
        if not entry_price or not stop_loss or entry_price == stop_loss:
            return 0
        
        risk_per_share = abs(entry_price - stop_loss)
        if risk_per_share == 0:
            return 0
        
        max_risk = abs(st.session_state.risk_settings.trade_max_risk)
        if max_risk <= 0:
            return 0
        
        recommended = int(max_risk / risk_per_share)
        
        account_balance = st.session_state.risk_settings.account_balance
        position_value = entry_price * recommended
        
        # 确保仓位不超过账户余额的10%
        if position_value > account_balance * 0.1:
            recommended = int((account_balance * 0.1) / entry_price)
        
        return max(1, recommended)  # 确保至少返回1

    def is_trading_locked(self) -> bool:
        """检查是否应该禁止开仓"""
        trading_day = st.session_state.current_trading_day
        risk_settings = st.session_state.risk_settings
        
        if trading_day.daily_pnl <= risk_settings.daily_max_loss:
            return True
        
        if trading_day.consecutive_losses >= risk_settings.max_consecutive_losses:
            return True
        
        return False

    def render_enhanced_open_trade_form(self, stock: StockAnalysis, stock_index: int):
        trading_day = st.session_state.current_trading_day
        
        if self.is_trading_locked():
            st.error("🚨 交易已被锁定：已达到风险限额！")
            return
        
        # 使用st.form_submit_button的独特key来防止重复提交
        form_key = f"open_trade_{stock.symbol}_{stock_index}_{len(trading_day.trades)}_{datetime.now().timestamp()}"
        # 在session state中跟踪表单提交状态
        if f"submitted_{form_key}" not in st.session_state:
            st.session_state[f"submitted_{form_key}"] = False

        with st.form(form_key, clear_on_submit=True):
            st.subheader("开仓")
            direction = st.radio(
                "开仓方向",
                ["做多 (Long)", "做空 (Short)"],
                key=f"dir_{form_key}",
                horizontal=True
            )

            col1, col2 = st.columns(2)
            with col1:
                entry_price = st.number_input(
                    "入场价格($)",
                    value=stock.trading_scenarios[stock.active_scenario_index].plan_entry,
                    key=f"entry_{form_key}",
                    format="%.2f"
                )
                recommended_shares = self.calculate_recommended_shares(
                    "L" if direction == "做多 (Long)" else "S",
                    entry_price,
                    stock.trading_scenarios[stock.active_scenario_index].plan_stop_loss
                )
                
                # 修复股数默认值计算
                if recommended_shares > 0:
                    default_shares = min(
                        stock.trading_scenarios[stock.active_scenario_index].plan_shares or recommended_shares, 
                        recommended_shares
                    )
                else:
                    default_shares = stock.trading_scenarios[stock.active_scenario_index].plan_shares or 100
                
                # 确保默认值不小于1
                default_shares = max(1, default_shares)
                
                shares = st.number_input(
                    "股数",
                    value=default_shares,
                    key=f"shares_{form_key}",
                    min_value=1,
                    help=f"推荐最大股数: {recommended_shares:,} (基于风险控制)" if recommended_shares > 0 else "无法计算推荐股数"
                )
                
                st.write("**交易策略**")
                selected_tags = st.multiselect(
                    "选择策略标签",
                    self.strategy_tags,
                    key=f"tags_{form_key}"
                )
                # 选择交易情景
                if len(stock.trading_scenarios) > 1:
                    scenario_names = [f"{i+1}. {scenario.scenario_name}" for i, scenario in enumerate(stock.trading_scenarios)]
                    selected_scenario = st.selectbox(
                        "选择交易情景",
                        options=scenario_names,
                        key=f"scenario_{form_key}"
                    )
                    used_scenario = selected_scenario
                else:
                    used_scenario = stock.trading_scenarios[0].scenario_name
            
            with col2:
                stop_loss = st.number_input(
                    "止损位($)",
                    value=stock.trading_scenarios[stock.active_scenario_index].plan_stop_loss,
                    key=f"stop_{form_key}",
                    format="%.2f"
                )
                target_price = st.number_input(
                    "止盈位($)",
                    value=stock.trading_scenarios[stock.active_scenario_index].plan_target,
                    key=f"target_{form_key}",
                    format="%.2f"
                )
                
                if entry_price and stop_loss and shares:
                    risk_data = self.calculate_trade_risk(
                        "L" if direction == "做多 (Long)" else "S",
                        entry_price,
                        stop_loss,
                        shares
                    )
                    
                    st.write("**风险分析**")
                    risk_color = "red" if risk_data['is_over_risk'] else "orange" if risk_data['risk_ratio'] > 0.8 else "green"
                    st.write(f"风险金额: <span style='color:{risk_color}'>${risk_data['total_risk']:.2f}</span>", 
                            unsafe_allow_html=True)
                    
                    st.write(f"单笔风险: {risk_data['risk_ratio']:.1%}")
                    st.write(f"单日风险: {risk_data['daily_risk_ratio']:.1%}")
                    
                    if target_price and entry_price != target_price:
                        if direction == "做多 (Long)":
                            reward = (target_price - entry_price) * shares
                        else:
                            reward = (entry_price - target_price) * shares
                        
                        if risk_data['total_risk'] > 0:
                            rr_ratio = reward / risk_data['total_risk']
                            rr_color = "green" if rr_ratio >= 2 else "orange" if rr_ratio >= 1 else "red"
                            st.write(f"风险回报比: <span style='color:{rr_color}'>1:{rr_ratio:.2f}</span>", 
                                    unsafe_allow_html=True)
                    
                    if risk_data['is_over_risk']:
                        st.error("⚠️ 超过单笔风险限额！")
                    elif risk_data['risk_ratio'] > 0.8:
                        st.warning("⚠️ 接近单笔风险限额")
            
            trade_notes = st.text_area(
                "交易笔记",
                placeholder="记录开仓理由、市场情况",
                key=f"notes_{form_key}"
            )

            st.markdown("---")
            st.subheader("🧠 交易心理记录")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # 心理状态评分
                st.write("**当前心理状态评分**")
                psychology = TradePsychology()
                
                psychology.discipline_score = st.slider(
                    "纪律性", 1, 10, 5,
                    help="能否严格执行交易计划",
                    key=f"discipline_{form_key}"
                )
                
                psychology.emotion_control_score = st.slider(
                    "情绪控制", 1, 10, 5,
                    help="面对波动时保持冷静的能力",
                    key=f"emotion_{form_key}"
                )
                
                psychology.confidence_score = st.slider(
                    "自信心", 1, 10, 5,
                    help="对本次交易的信心程度",
                    key=f"confidence_{form_key}"
                )
                
                psychology.patience_score = st.slider(
                    "耐心度", 1, 10, 5,
                    help="等待最佳时机的耐心",
                    key=f"patience_{form_key}"
                )
            
            with col2:
                # 心理标签选择
                st.write("**选择心理状态标签**")
                selected_psych_tags = st.multiselect(
                    "心理标签",
                    self.psychological_tags,
                    key=f"psych_tags_{form_key}",
                    help="选择描述当前心理状态的标签"
                )
                psychology.psychological_tags = selected_psych_tags
                
                # 交易前心态
                psychology.pre_trade_mindset = st.text_area(
                    "交易前心态",
                    placeholder="记录开仓前的想法、情绪、顾虑...",
                    key=f"pre_mindset_{form_key}",
                    height=80
                )
            
            submitted = st.form_submit_button(
                        "📥 执行开仓", 
                        use_container_width=True, 
                        type="primary",
                        disabled=st.session_state[f"submitted_{form_key}"]  # 禁用已提交的表单
                    )
        
            if submitted and not st.session_state[f"submitted_{form_key}"]:
                # 标记为已提交
                st.session_state[f"submitted_{form_key}"] = True
                
                try:
                    # 创建交易对象
                    new_trade = Trade(
                        id=str(uuid.uuid4()),
                        symbol=stock.symbol,
                        direction="L" if direction == "做多 (Long)" else "S",
                        entry_price=entry_price,
                        exit_price=0.0,
                        shares=shares,
                        stop_loss=stop_loss,
                        psychology=psychology,
                        pnl=0.0,
                        is_win=False,
                        timestamp=datetime.now().strftime("%H:%M:%S"),
                        status="open",
                        date=trading_day.date,
                        strategy_tags=selected_tags,
                        trade_notes=trade_notes,
                        used_scenario=used_scenario  # 添加使用的交易情景
                    )
                    
                    trading_day.trades.append(new_trade)
                    self.save_current_day()
                    st.success(f"✅ {stock.symbol} 开仓成功")
                    
                    # 短暂延迟后重新运行
                    import time
                    time.sleep(0.5)
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"开仓失败: {str(e)}")
                    # 出错时重置提交状态
                    st.session_state[f"submitted_{form_key}"] = False

    def render_quick_close_interface(self, stock: StockAnalysis):
        """快捷平仓界面"""
        trading_day = st.session_state.current_trading_day
        open_trades = [t for t in trading_day.trades if t.symbol == stock.symbol and t.status == "open"]
        
        if not open_trades:
            return
        
        st.subheader("🚀 平仓")
        
        col1, col2 = st.columns(2, vertical_alignment="bottom")
        with col1:
            preset_exit_price = st.number_input(
                "预设平仓价",
                value=stock.trading_scenarios[stock.active_scenario_index].plan_target,
                key=f"preset_exit_{stock.symbol}",
                format="%.2f"
            )
        
        with col2:
            if st.button(f"按预设价快速平仓", key=f"preset_close_{stock.symbol}", use_container_width=True):
                for trade in open_trades:
                    self.close_trade(trade, preset_exit_price)
                st.success(f"按预设价平仓完成")
                st.rerun()
        
        st.markdown("---")
        
        for trade in open_trades:
            self.render_quick_trade_position(trade, stock)

    def render_quick_trade_position(self, trade: Trade, stock: StockAnalysis):
        """快捷持仓显示和平仓"""
        direction_icon = "🟢" if trade.direction == "L" else "🔴"
        
        with st.container():
            col1, col2, col3, col4 = st.columns(4, vertical_alignment="center")
            
            with col1:
                st.write(f"{direction_icon} **{trade.shares:,}股**")
            with col2:
                st.write(f"入场: ${trade.entry_price:.2f}")
            with col3:
                exit_price = st.number_input(
                    "平仓价",
                    value=trade.entry_price,
                    key=f"quick_exit_{trade.id}",
                    format="%.2f",
                    label_visibility="collapsed"
                )
            
            with col4:
                if st.button("平仓", key=f"quick_close_{trade.id}", use_container_width=True):
                    self.close_trade(trade, exit_price)
                    st.success("平仓完成")
                    st.rerun()

    def close_trade(self, trade: Trade, exit_price: float):
        """平仓交易"""
        trading_day = st.session_state.current_trading_day
        
        if trade.direction == "L":
            realized_pnl = (exit_price - trade.entry_price) * trade.shares
        else:
            realized_pnl = (trade.entry_price - exit_price) * trade.shares
        
        trade.exit_price = exit_price
        trade.pnl = realized_pnl
        trade.is_win = realized_pnl > 0
        trade.status = "closed"
        
        trading_day.daily_pnl += realized_pnl
        
        if realized_pnl <= 0:
            trading_day.consecutive_losses += 1
        else:
            trading_day.consecutive_losses = 0
        
        self.save_current_day()

    def render_pre_market_checklist(self):
        """盘前准备清单"""
        st.subheader("1. CheckList")
        
        trading_day = st.session_state.current_trading_day
        checklist = trading_day.pre_market_checklist

        checklist['data_feed_checked'] = st.checkbox(
            "数据源连接正常", 
            value=checklist['data_feed_checked']
        )
        checklist['internet_stable'] = st.checkbox(
            "网络连接稳定", 
            value=checklist['internet_stable']
        )
        checklist['trading_platform_ready'] = st.checkbox(
            "交易平台就绪", 
            value=checklist['trading_platform_ready']
        )
        checklist['risk_limits_reviewed'] = st.checkbox(
            "风险限额确认", 
            value=checklist['risk_limits_reviewed']
        )
        checklist['watchlist_prepared'] = st.checkbox(
            "观察池准备完成", 
            value=checklist['watchlist_prepared']
        )

    def render_enhanced_post_market_analysis(self):
        """增强的盘后分析"""
        trading_day = st.session_state.current_trading_day
        closed_trades = [t for t in trading_day.trades if t.status == "closed"]
        
        if not closed_trades:
            return
        
        st.subheader("📈 策略绩效分析")
        
        strategy_performance = {}
        scenario_performance = {}
        
        for trade in closed_trades:
            # 策略标签分析
            for tag in trade.strategy_tags:
                if tag not in strategy_performance:
                    strategy_performance[tag] = {'trades': 0, 'pnl': 0, 'wins': 0}
                strategy_performance[tag]['trades'] += 1
                strategy_performance[tag]['pnl'] += trade.pnl
                if trade.is_win:
                    strategy_performance[tag]['wins'] += 1
            
            # 交易情景分析
            if trade.used_scenario:
                if trade.used_scenario not in scenario_performance:
                    scenario_performance[trade.used_scenario] = {'trades': 0, 'pnl': 0, 'wins': 0}
                scenario_performance[trade.used_scenario]['trades'] += 1
                scenario_performance[trade.used_scenario]['pnl'] += trade.pnl
                if trade.is_win:
                    scenario_performance[trade.used_scenario]['wins'] += 1
        
        if strategy_performance:
            strategy_data = []
            for strategy, stats in strategy_performance.items():
                win_rate = (stats['wins'] / stats['trades']) * 100 if stats['trades'] > 0 else 0
                strategy_data.append({
                    '策略': strategy,
                    '交易次数': stats['trades'],
                    '胜率': f"{win_rate:.1f}%",
                    '总盈亏': f"${stats['pnl']:.2f}",
                    '平均盈亏': f"${stats['pnl']/stats['trades']:.2f}" if stats['trades'] > 0 else "$0.00"
                })
            
            df_strategy = pd.DataFrame(strategy_data)
            st.dataframe(df_strategy, use_container_width=True)
        
        if scenario_performance:
            scenario_data = []
            for scenario, stats in scenario_performance.items():
                win_rate = (stats['wins'] / stats['trades']) * 100 if stats['trades'] > 0 else 0
                scenario_data.append({
                    '交易情景': scenario,
                    '交易次数': stats['trades'],
                    '胜率': f"{win_rate:.1f}%",
                    '总盈亏': f"${stats['pnl']:.2f}"
                })
            
            df_scenario = pd.DataFrame(scenario_data)
            st.write("**交易情景绩效**")
            st.dataframe(df_scenario, use_container_width=True)
        
        st.subheader("📝 交易笔记回顾")
        for trade in closed_trades:
            if trade.trade_notes:
                with st.expander(f"{trade.symbol} - {trade.timestamp} - {trade.used_scenario}"):
                    st.write(trade.trade_notes)

    def render_sidebar(self):
        """渲染侧边栏（集成交易规则和感悟）"""
        with st.sidebar:
            st.title(self.t("app_title"))
            
            stage_icons = {
                "pre_market": self.t("pre_market"),
                "in_market": self.t("in_market"), 
                "post_market": self.t("post_market")
            }
            
            current_stage = st.session_state.current_stage
            st.info(f"当前阶段: {stage_icons[current_stage]}")
            
            menu_options = [
                self.t("today_trading"),
                self.t("historical_review"), 
                self.t("settings")
            ]
            
            selected = st.radio("导航菜单", menu_options)
            risk_settings = st.session_state.risk_settings
            
            # 显示交易规则和感悟
            if risk_settings.show_rules_in_sidebar:
                if risk_settings.trading_rules:
                    with st.expander("📋 交易规则", expanded=True):
                        # 使用st.write，它会自动处理换行符
                        rules_content = risk_settings.trading_rules.strip()
                        st.write(rules_content)
            
                if risk_settings.trading_insights:
                    with st.expander("💡 交易感悟", expanded=False):
                        # 使用st.write，它会自动处理换行符
                        insights_content = risk_settings.trading_insights.strip()
                        st.write(insights_content)
            
            # 语言切换
            current_lang = "中/EN" if st.session_state.risk_settings.language == "zh" else "EN/中"
            if st.button(f"🌐 {current_lang}", use_container_width=True, key="lang_toggle"):
                new_lang = "en" if st.session_state.risk_settings.language == "zh" else "zh"
                st.session_state.risk_settings.language = new_lang
                self.db.save_risk_settings(st.session_state.risk_settings)
                st.rerun()
            
            return selected

    def setup_risk_parameters(self):
        """风险参数设置"""
        st.header("⚙️ 设置页面")
        
        risk_settings = st.session_state.risk_settings
        
        tab1, tab2 = st.tabs(["风险控制", "交易规则与感悟"])
        
        with tab1:
            with st.form("risk_settings_form"):
                col1, col2 = st.columns(2)
                
                with col1:
                    daily_max_loss = st.number_input(
                        "单日最大亏损 ($)",
                        value=abs(risk_settings.daily_max_loss),
                        min_value=1.0,
                        step=10.0
                    )
                    trade_max_risk = st.number_input(
                        "单笔最大风险 ($)", 
                        value=abs(risk_settings.trade_max_risk),
                        min_value=1.0,
                        step=5.0
                    )
                    max_consecutive_losses = st.number_input(
                        "最大连续亏损次数",
                        value=risk_settings.max_consecutive_losses,
                        min_value=1,
                        max_value=10
                    )
                
                with col2:
                    watchlist_size = st.number_input(
                        "观察池大小",
                        value=risk_settings.watchlist_size,
                        min_value=1,
                        max_value=20
                    )
                    account_balance = st.number_input(
                        "初始金额 ($)",
                        value=risk_settings.account_balance,
                        min_value=1000.0,
                        step=1000.0
                    )
                    min_stock_price = st.number_input(
                        "最小股价 ($)",
                        value=risk_settings.min_stock_price,
                        min_value=0.1,
                        step=0.1
                    )
                    max_stock_price = st.number_input(
                        "最大股价 ($)",
                        value=risk_settings.max_stock_price,
                        min_value=1.0,
                        step=1.0
                    )
                
                if st.form_submit_button("💾 保存风险设置", use_container_width=True):
                    risk_settings.daily_max_loss = -daily_max_loss
                    risk_settings.trade_max_risk = -trade_max_risk
                    risk_settings.max_consecutive_losses = max_consecutive_losses
                    risk_settings.watchlist_size = watchlist_size
                    risk_settings.account_balance = account_balance
                    risk_settings.min_stock_price = min_stock_price
                    risk_settings.max_stock_price = max_stock_price
                    
                    self.db.save_risk_settings(risk_settings)
                    st.success("风险设置已保存！")
                    st.rerun()
        
        with tab2:
            st.write("在这里写下你的日内交易规则与感悟，方便随时看到")
            
            col1, col2 = st.columns(2)
            
            with col1:
                trading_rules = st.text_area(
                    "交易规则",
                    value=risk_settings.trading_rules,
                    height=200,
                    placeholder="写下你的交易规则...\n例如：\n- 单笔亏损不超过2%\n- 不在新闻发布时交易\n- 严格执行止损"
                )
            
            with col2:
                trading_insights = st.text_area(
                    "交易感悟",
                    value=risk_settings.trading_insights,
                    height=200,
                    placeholder="记录交易心得和感悟...\n例如：\n- 情绪控制比技术更重要\n- 耐心等待最佳时机\n- 复盘是进步的关键"
                )
            
            show_in_sidebar = st.checkbox(
                "在侧边栏显示规则和感悟",
                value=risk_settings.show_rules_in_sidebar
            )
            
            if st.button("💾 保存规则与感悟", use_container_width=True):
                risk_settings.trading_rules = trading_rules
                risk_settings.trading_insights = trading_insights
                risk_settings.show_rules_in_sidebar = show_in_sidebar
                self.db.save_risk_settings(risk_settings)
                st.success("规则与感悟已保存！")
                st.rerun()
        
    def historical_review(self):
        """历史复盘（增强版，包含心理分析）"""
        st.header("📊 历史交易复盘")
        
        dates = self.db.get_all_trading_dates()
        
        if not dates:
            st.info("暂无历史交易数据")
            return
        
        selected_date = st.selectbox("选择复盘日期", dates)
        
        if selected_date:
            trading_day = self.db.load_trading_day(selected_date)
            if trading_day:
                # 显示当日概况
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("当日盈亏", f"${trading_day.daily_pnl:.2f}")
                with col2:
                    st.metric("交易次数", len(trading_day.trades))
                with col3:
                    winning_trades = len([t for t in trading_day.trades if t.is_win])
                    win_rate = (winning_trades / len(trading_day.trades)) * 100 if trading_day.trades else 0
                    st.metric("胜率", f"{win_rate:.1f}%")
                with col4:
                    st.metric("连续亏损", trading_day.consecutive_losses)
                
                # 新增：历史心理分析
                self.render_historical_psychology_analysis(trading_day)
                
                                # 显示交易详情（增强版）
                st.subheader("交易记录")
                if trading_day.trades:
                    # 创建增强的交易记录表格
                    trade_data = []
                    for trade in trading_day.trades:
                        # 安全获取心理数据
                        psych = getattr(trade, 'psychology', TradePsychology())
                        avg_psych_score = (
                            getattr(psych, 'discipline_score', 5) + 
                            getattr(psych, 'emotion_control_score', 5) + 
                            getattr(psych, 'confidence_score', 5) + 
                            getattr(psych, 'patience_score', 5)
                        ) / 4
                        
                        trade_data.append({
                            "股票": trade.symbol,
                            "方向": "做多" if trade.direction == "L" else "做空",
                            "入场价": trade.entry_price,
                            "出场价": trade.exit_price,
                            "股数": trade.shares,
                            "盈亏": trade.pnl,
                            "状态": "盈利" if trade.is_win else "亏损",
                            "时间": trade.timestamp,
                            "交易情景": trade.used_scenario,
                            "心理评分": f"{avg_psych_score:.1f}/10"  # 新增心理评分列
                        })
                    
                    df = pd.DataFrame(trade_data)
                    st.dataframe(df, use_container_width=True)
                
                # 显示复盘笔记
                if trading_day.review_notes:
                    st.subheader("复盘笔记")
                    st.text_area("复盘内容", trading_day.review_notes, height=200, disabled=True)

    def render_historical_psychology_analysis(self, trading_day: TradingDay):
        """历史心理分析"""
        closed_trades = [t for t in trading_day.trades if t.status == "closed"]
        
        if not closed_trades:
            return

        # 过滤有心理数据的交易
        valid_trades = [t for t in closed_trades if hasattr(t, 'psychology') and t.psychology is not None]
        
        if not valid_trades:
            st.info("该交易日暂无心理分析数据")
            return
        
        # 心理评分概览
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            avg_discipline = sum(getattr(t.psychology, 'discipline_score', 5) for t in valid_trades) / len(valid_trades)
            st.metric("纪律性", f"{avg_discipline:.1f}/10")
        
        with col2:
            avg_emotion = sum(getattr(t.psychology, 'emotion_control_score', 5) for t in valid_trades) / len(valid_trades)
            st.metric("情绪控制", f"{avg_emotion:.1f}/10")
        
        with col3:
            avg_confidence = sum(getattr(t.psychology, 'confidence_score', 5) for t in valid_trades) / len(valid_trades)
            st.metric("自信心", f"{avg_confidence:.1f}/10")
        
        with col4:
            avg_patience = sum(getattr(t.psychology, 'patience_score', 5) for t in valid_trades) / len(valid_trades)
            st.metric("耐心度", f"{avg_patience:.1f}/10")
        
        # 心理标签分析
        st.subheader("心理模式分析")
        
        # 收集所有心理标签
        all_tags = []
        for trade in valid_trades:
            tags = getattr(trade.psychology, 'psychological_tags', [])
            all_tags.extend(tags)
        
        if all_tags:
            tag_counts = {}
            for tag in all_tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
            # 显示标签统计
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**最常见心理模式**")
                for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                    percentage = (count / len(valid_trades)) * 100
                    st.write(f"• {tag}: {count}次 ({percentage:.1f}%)")
            
            with col2:
                st.write("**需要关注的问题**")
                # 找出负面标签
                negative_tags = {tag: count for tag, count in tag_counts.items() 
                            if any(keyword in tag for keyword in ['冲动', '恐惧', '报复', '过度', '随意', '忘记'])}
                for tag, count in sorted(negative_tags.items(), key=lambda x: x[1], reverse=True)[:5]:
                    st.write(f"• {tag}: {count}次")
        else:
            st.info("暂无心理标签数据")
        
        # 按心理评分分组
        high_score_trades = [t for t in valid_trades 
                            if (getattr(t.psychology, 'discipline_score', 5) + 
                                getattr(t.psychology, 'emotion_control_score', 5)) >= 14]  # 两项高分
        
        low_score_trades = [t for t in valid_trades 
                        if (getattr(t.psychology, 'discipline_score', 5) + 
                            getattr(t.psychology, 'emotion_control_score', 5)) <= 8]   # 两项低分
        
        if high_score_trades and low_score_trades:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                high_win_rate = len([t for t in high_score_trades if t.is_win]) / len(high_score_trades)
                st.metric("高心理评分胜率", f"{high_win_rate:.1%}")
            
            with col2:
                low_win_rate = len([t for t in low_score_trades if t.is_win]) / len(low_score_trades)
                st.metric("低心理评分胜率", f"{low_win_rate:.1%}")
            
            with col3:
                high_avg_pnl = sum(t.pnl for t in high_score_trades) / len(high_score_trades)
                low_avg_pnl = sum(t.pnl for t in low_score_trades) / len(low_score_trades)
                improvement = high_avg_pnl - low_avg_pnl
                st.metric("心理改善收益", f"${improvement:.2f}")
        
        # 详细心理记录
        st.subheader("心理记录")
        for trade in valid_trades:
            with st.expander(f"{trade.symbol} - {trade.timestamp} - 心理分析"):
                self.render_single_trade_psychology_detail(trade)

    def render_single_trade_psychology_detail(self, trade: Trade):
        """单笔交易心理详情"""
        psych = getattr(trade, 'psychology', TradePsychology())
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**心理评分**")
            scores = [
                ("纪律性", getattr(psych, 'discipline_score', 5)),
                ("情绪控制", getattr(psych, 'emotion_control_score', 5)),
                ("自信心", getattr(psych, 'confidence_score', 5)),
                ("耐心度", getattr(psych, 'patience_score', 5))
            ]
            
            for name, score in scores:
                color = "green" if score >= 7 else "orange" if score >= 4 else "red"
                st.write(f"{name}: <span style='color:{color}'>{score}/10</span>", 
                        unsafe_allow_html=True)
        
        with col2:
            tags = getattr(psych, 'psychological_tags', [])
            if tags:
                st.write("**心理标签**")
                for tag in tags:
                    st.write(f"• {tag}")
            else:
                st.write("**心理标签**")
                st.info("无标签记录")
        
        # 心态记录
        pre_mindset = getattr(psych, 'pre_trade_mindset', "")
        if pre_mindset:
            st.write("**交易前心态**")
            st.info(pre_mindset)
        
        post_reflection = getattr(psych, 'post_trade_reflection', "")
        if post_reflection:
            st.write("**交易后反思**")
            st.success(post_reflection)
        
        # 交易结果关联
        st.write("**交易结果**")
        result_color = "green" if trade.is_win else "red"
        result_text = "盈利" if trade.is_win else "亏损"
        st.write(f"结果: <span style='color:{result_color}; font-weight:bold'>{result_text} ${trade.pnl:.2f}</span>", 
                unsafe_allow_html=True)
    
    def historical_revieweee(self):
        """历史复盘"""
        st.header("📊 历史交易复盘")
        
        dates = self.db.get_all_trading_dates()
        
        if not dates:
            st.info("暂无历史交易数据")
            return
        
        selected_date = st.selectbox("选择复盘日期", dates)
        
        if selected_date:
            trading_day = self.db.load_trading_day(selected_date)
            if trading_day:
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("当日盈亏", f"${trading_day.daily_pnl:.2f}")
                with col2:
                    st.metric("交易次数", len(trading_day.trades))
                with col3:
                    winning_trades = len([t for t in trading_day.trades if t.is_win])
                    win_rate = (winning_trades / len(trading_day.trades)) * 100 if trading_day.trades else 0
                    st.metric("胜率", f"{win_rate:.1f}%")
                with col4:
                    st.metric("连续亏损", trading_day.consecutive_losses)
                
                st.subheader("交易记录")
                if trading_day.trades:
                    trade_data = []
                    for trade in trading_day.trades:
                        trade_data.append({
                            "股票": trade.symbol,
                            "方向": "做多" if trade.direction == "L" else "做空",
                            "入场价": trade.entry_price,
                            "出场价": trade.exit_price,
                            "股数": trade.shares,
                            "盈亏": trade.pnl,
                            "状态": "盈利" if trade.is_win else "亏损",
                            "时间": trade.timestamp,
                            "交易情景": trade.used_scenario
                        })
                    
                    df = pd.DataFrame(trade_data)
                    st.dataframe(df, use_container_width=True)
                
                if trading_day.review_notes:
                    st.subheader("复盘笔记")
                    st.text_area("复盘内容", trading_day.review_notes, height=200, disabled=True)

    def render_stock_plan(self, stock: StockAnalysis):
        st.subheader(f"📋 {stock.symbol} 交易计划")
        
        # 情景选择
        if len(stock.trading_scenarios) > 1:
            scenario_names = [f"{i+1}. {scenario.scenario_name}" for i, scenario in enumerate(stock.trading_scenarios)]
            selected_index = st.selectbox(
                "选择交易情景",
                options=range(len(scenario_names)),
                format_func=lambda x: scenario_names[x],
                key=f"scenario_select_{stock.symbol}"
            )
            stock.active_scenario_index = selected_index
        else:
            selected_index = 0
        
        current_scenario = stock.trading_scenarios[selected_index]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**关键价位**")
            st.write(f"昨日收盘价: ${stock.prev_close:.2f}")
            st.write(f"支撑位1: ${stock.support1:.2f}")
            st.write(f"支撑位2: ${stock.support2:.2f}")
            st.write(f"阻力位1: ${stock.resistance1:.2f}")
            st.write(f"阻力位2: ${stock.resistance2:.2f}")
        with col2:
            st.write(f"**{current_scenario.scenario_name}**")
            if current_scenario.condition:
                st.write(f"条件: {current_scenario.condition}")
            st.write(f"入场价格: ${current_scenario.plan_entry:.2f}")
            st.write(f"购入股数: {current_scenario.plan_shares:,}")
            st.write(f"止损价格: ${current_scenario.plan_stop_loss:.2f}")
            st.write(f"止盈价格: ${current_scenario.plan_target:.2f}")

    def pre_market_analysis(self):
        """盘前分析界面"""
        st.header("🌅 盘前准备")
        
        trading_day = st.session_state.current_trading_day
        col1, col2= st.columns([1, 2])
        with col1:
            with st.container():
                self.render_pre_market_checklist()
        with col2:
            with st.container():
                st.subheader(
                    "2. 市场情绪分析", help="评估当前市场整体情绪状态，帮助制定交易策略"
                )
                trading_day.market_sentiment['overall_sentiment'] = st.select_slider(
                    "整体市场情绪",
                    help="反映投资者普遍的心理状态",
                    options=["极度悲观", "悲观", "中性", "乐观", "极度乐观"],
                    value=trading_day.market_sentiment.get('overall_sentiment', '中性')
                )
            
                trading_day.market_sentiment['market_trend'] = st.select_slider(
                    "市场趋势",
                    help="当前市场的主要方向",
                    options=["强烈下跌", "下跌", "震荡", "上涨", "强烈上涨"],
                    value=trading_day.market_sentiment.get('market_trend', '震荡')
                )
            
                trading_day.market_sentiment['volatility'] = st.select_slider(
                    "市场波动率",
                    help="市场波动程度，影响交易风险",
                    options=["极低", "低", "中等", "高", "极高"],
                    value=trading_day.market_sentiment.get('volatility', '中等')
                )
        
        st.subheader("3. WatchList")
        
        import_col1, import_col2 = st.columns([2, 1])
        
        with import_col1:
            uploaded_file = st.file_uploader(
                "📁 CSV批量导入观察池", 
                type=['csv'],
                help="上传CSV文件批量导入股票数据"
            )
        
        with import_col2:
            # 提供CSV模板下载
            if st.button("📥 下载CSV模板", use_container_width=True):
                self.download_csv_template()
        
        if uploaded_file is not None:
            try:
                self.process_csv_upload(uploaded_file)
                st.success("✅ CSV数据导入成功！")
                st.rerun()
            except Exception as e:
                st.error(f"❌ CSV导入失败: {str(e)}")
        st.write(f"最多可添加 {st.session_state.risk_settings.watchlist_size} 只股票")
        
        watchlist_tabs = st.tabs([f"股票 #{i+1}" for i in range(st.session_state.risk_settings.watchlist_size)])
        
        for i, tab in enumerate(watchlist_tabs):
            with tab:
                self.render_stock_analysis_form(i)
        
        if st.button("✅ 完成盘前准备", type="primary", key="complete_pre_market", use_container_width=True):
            missing_fields = []
            # 检查是否至少有一个股票
            has_complete_watchlist = any(
                form_data.get('symbol', '').strip() 
                for form_data in st.session_state.watchlist_forms
            )
            if not has_complete_watchlist:
                missing_fields.append("观察池（至少添加一个股票）")
            
            # 如果有缺失项，显示错误
            if missing_fields:
                st.error(f"请完成以下必填项：{', '.join(missing_fields)}")
            else:
                trading_day.watchlist = []
                for i in range(st.session_state.risk_settings.watchlist_size):
                    form_data = st.session_state.watchlist_forms[i]
                    if form_data.get('symbol'):
                        scenarios = []
                        if 'scenarios' in form_data:
                            for scenario_data in form_data['scenarios']:
                                scenarios.append(TradingScenario(**scenario_data))
                        else:
                            # 创建默认情景
                            scenarios = [TradingScenario(
                                scenario_name="默认计划",
                                plan_entry=form_data.get('plan_entry', 0.0),
                                plan_stop_loss=form_data.get('plan_stop_loss', 0.0),
                                plan_target=form_data.get('plan_target', 0.0),
                                plan_shares=form_data.get('plan_shares', 0)
                            )]
                        
                        stock = StockAnalysis(
                            symbol=form_data.get('symbol', ''),
                            gap=form_data.get('gap', 0.0),
                            relative_volume=form_data.get('relative_volume', '>3x'),
                            float_size=form_data.get('float_size', '<10M'),
                            news_catalyst=form_data.get('news_catalyst', ''),
                            support1=form_data.get('support1', 0.0),
                            support2=form_data.get('support2', 0.0),
                            resistance1=form_data.get('resistance1', 0.0),
                            resistance2=form_data.get('resistance2', 0.0),
                            prev_close=form_data.get('prev_close', 0.0),
                            vwap=form_data.get('vwap', 0.0),
                            plan_entry=form_data.get('plan_entry', 0.0),
                            plan_stop_loss=form_data.get('plan_stop_loss', 0.0),
                            plan_target=form_data.get('plan_target', 0.0),
                            plan_shares=form_data.get('plan_shares', 0),
                            trading_scenarios=scenarios
                        )
                        trading_day.watchlist.append(stock)
                
                st.session_state.current_stage = "in_market"
                self.save_current_day()
                st.success("✅ 盘前准备完成！进入盘中交易阶段")
                st.rerun()

    def in_market_trading(self):
        """盘中交易界面"""
        st.header("📈 盘中交易")
        
        trading_day = st.session_state.current_trading_day
        
        if self.is_trading_locked():
            st.error("🚨 交易锁定中：已达到风险限额！今日无法开新仓。")
        
        end_col1, end_col2 = st.columns([3, 1])
        with end_col2:
            if st.button("🏁 结束当日交易", type="primary", key="end_trading_day", use_container_width=True):
                open_trades = [t for t in trading_day.trades if t.status == "open"]
                if open_trades:
                    st.warning(f"⚠️ 还有 {len(open_trades)} 笔未平仓交易！")
                else:
                    st.session_state.current_stage = "post_market"
                    self.save_current_day()
                    st.success("进入盘后复盘阶段")
                    st.rerun()
        
        self.render_stock_based_trading_interface()

    def render_stock_based_trading_interface(self):
        """股票交易界面"""
        trading_day = st.session_state.current_trading_day
        
        if not trading_day.watchlist:
            st.info("📭 观察池为空，请先完成盘前准备")
            return
        
        tabs = st.tabs([f"{stock.symbol}" for stock in trading_day.watchlist])
        
        for i, (tab, stock) in enumerate(zip(tabs, trading_day.watchlist)):
            with tab:
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    self.render_stock_plan(stock)
                
                with col2:
                    self.render_enhanced_open_trade_form(stock, i)
                    self.render_quick_close_interface(stock)

    def post_market_review(self):
        """盘后复盘界面"""
        st.header("📊 盘后复盘")
        
        trading_day = st.session_state.current_trading_day
        
        st.subheader("1. 当日交易统计")
        
        closed_trades = [t for t in trading_day.trades if t.status == "closed"]
        open_trades = [t for t in trading_day.trades if t.status == "open"]
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总交易次数", len(closed_trades))
        with col2:
            winning_trades = len([t for t in closed_trades if t.is_win])
            win_rate = (winning_trades / len(closed_trades)) * 100 if closed_trades else 0
            st.metric("胜率", f"{win_rate:.1f}%")
        with col3:
            total_pnl = sum(t.pnl for t in closed_trades)
            st.metric("总盈亏", f"${total_pnl:.2f}")
        with col4:
            st.metric("连续亏损", trading_day.consecutive_losses)
        
        if closed_trades:
            self.render_enhanced_post_market_analysis()
            st.markdown("---")
        
        st.subheader("2. 交易历史")
        
        if closed_trades:
            trade_data = []
            for trade in closed_trades:
                trade_data.append({
                    "股票": trade.symbol,
                    "方向": "做多" if trade.direction == "L" else "做空",
                    "策略标签": ", ".join(trade.strategy_tags),
                    "交易情景": trade.used_scenario,
                    "入场价": f"${trade.entry_price:.2f}",
                    "出场价": f"${trade.exit_price:.2f}",
                    "股数": f"{trade.shares:,}",
                    "盈亏": f"${trade.pnl:.2f}",
                    "结果": "盈利" if trade.is_win else "亏损",
                    "时间": trade.timestamp
                })
            
            df = pd.DataFrame(trade_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("📭 没有交易记录可显示")
        

        # 在现有复盘后添加心理分析
        st.subheader("3. 交易心理")
        self.render_psychology_dashboard()
        
        # 为每笔交易添加心理复盘
        st.subheader("4. 逐笔心理复盘")
        for trade in closed_trades:
            self.render_psychology_review(trade)

        st.subheader("5. 盘后复盘总结")
        review_notes = st.text_area(
            "复盘笔记",
            value=trading_day.review_notes,
            height=200,
            placeholder="记录今日交易的收获、教训、改进点..."
        )

        if st.button("💾 保存复盘", type="primary"):
            trading_day.review_notes = review_notes
            self.save_current_day()
            st.success("复盘笔记已保存")

    def render_stock_analysis_form(self, index: int):
        """简化版股票分析表单"""
        if index >= len(st.session_state.watchlist_forms):
            st.session_state.watchlist_forms.append({})
        
        form_data = st.session_state.watchlist_forms[index]
        
        # 使用columns布局，更加紧凑
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.write("**基本信息**")
            
            # 核心字段 - 水平排列
            core_col1, core_col2, core_col3 = st.columns(3)
            
            with core_col1:
                symbol = st.text_input(
                    "股票代码*", 
                    value=form_data.get('symbol', ''),
                    key=f"symbol_{index}",
                    placeholder="AAPL",
                    on_change=self.auto_save_watchlist
                )
                form_data['symbol'] = symbol
                
            with core_col2:
                prev_close = st.number_input(
                    "昨日收盘*", 
                    value=form_data.get('prev_close', 0.0),
                    key=f"close_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['prev_close'] = prev_close
                
            with core_col3:
                gap = st.number_input(
                    "缺口(%)", 
                    value=form_data.get('gap', 0.0),
                    key=f"gap_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['gap'] = gap
            
            # 第二行核心字段
            core2_col1, core2_col2, core2_col3 = st.columns(3)
            
            with core2_col1:
                rel_volume = st.selectbox(
                    "相对成交量", 
                    [">3x", ">5x", ">10x", ">20x"],
                    index=[">3x", ">5x", ">10x", ">20x"].index(form_data.get('relative_volume', '>3x')),
                    key=f"volume_{index}",
                    on_change=self.auto_save_watchlist
                )
                form_data['relative_volume'] = rel_volume
                
            with core2_col2:
                float_size = st.selectbox(
                    "流通盘",
                    ["<10M", "10M-50M", "50M-100M", ">100M"],
                    index=["<10M", "10M-50M", "50M-100M", ">100M"].index(form_data.get('float_size', '<10M')),
                    key=f"float_{index}",
                    on_change=self.auto_save_watchlist
                )
                form_data['float_size'] = float_size
                
            with core2_col3:
                news = st.text_input(
                    "新闻催化剂", 
                    value=form_data.get('news_catalyst', ''),
                    key=f"news_{index}",
                    placeholder="简要描述",
                    on_change=self.auto_save_watchlist
                )
                form_data['news_catalyst'] = news
        
        with col2:
            st.write("**交易计划**")
            
            # 简化的交易计划 - 垂直排列
            plan_entry = st.number_input(
                "入场价格*",
                value=form_data.get('plan_entry', 0.0),
                key=f"entry_{index}",
                format="%.2f",
                step=0.1,
                on_change=self.auto_save_watchlist
            )
            form_data['plan_entry'] = plan_entry
            
            plan_stop_loss = st.number_input(
                "止损价格*",
                value=form_data.get('plan_stop_loss', 0.0),
                key=f"stop_{index}",
                format="%.2f",
                step=0.1,
                on_change=self.auto_save_watchlist
            )
            form_data['plan_stop_loss'] = plan_stop_loss
            
            plan_target = st.number_input(
                "止盈价格*",
                value=form_data.get('plan_target', 0.0),
                key=f"target_{index}",
                format="%.2f",
                step=0.1,
                on_change=self.auto_save_watchlist
            )
            form_data['plan_target'] = plan_target
            
            plan_shares = st.number_input(
                "计划股数*",
                value=form_data.get('plan_shares', 0),
                key=f"shares_{index}",
                min_value=0,
                step=100,
                on_change=self.auto_save_watchlist
            )
            form_data['plan_shares'] = plan_shares
        
        # 高级选项 - 默认折叠
        with st.expander("📊 高级技术分析", expanded=False):
            adv_col1, adv_col2 = st.columns(2)
            
            with adv_col1:
                support1 = st.number_input(
                    "支撑位1", 
                    value=form_data.get('support1', 0.0),
                    key=f"s1_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['support1'] = support1
                
                support2 = st.number_input(
                    "支撑位2", 
                    value=form_data.get('support2', 0.0),
                    key=f"s2_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['support2'] = support2
                
                vwap = st.number_input(
                    "VWAP", 
                    value=form_data.get('vwap', 0.0),
                    key=f"vwap_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['vwap'] = vwap
            
            with adv_col2:
                resistance1 = st.number_input(
                    "阻力位1", 
                    value=form_data.get('resistance1', 0.0),
                    key=f"r1_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['resistance1'] = resistance1
                
                resistance2 = st.number_input(
                    "阻力位2", 
                    value=form_data.get('resistance2', 0.0),
                    key=f"r2_{index}", 
                    format="%.2f",
                    step=0.1,
                    on_change=self.auto_save_watchlist
                )
                form_data['resistance2'] = resistance2
        
        # 多情景交易计划 - 默认折叠
        with st.expander("🔄 多情景交易计划", expanded=False):
            if 'scenarios' not in form_data:
                form_data['scenarios'] = [{
                    'scenario_name': '默认计划',
                    'condition': '',
                    'plan_entry': form_data.get('plan_entry', 0.0),
                    'plan_stop_loss': form_data.get('plan_stop_loss', 0.0),
                    'plan_target': form_data.get('plan_target', 0.0),
                    'plan_shares': form_data.get('plan_shares', 0),
                    'probability': 0.5
                }]
            
            for i, scenario in enumerate(form_data['scenarios']):
                st.write(f"**情景 {i+1}**")
                
                scenario_col1, scenario_col2 = st.columns(2)
                
                with scenario_col1:
                    scenario['scenario_name'] = st.text_input(
                        "情景名称",
                        value=scenario['scenario_name'],
                        key=f"scenario_name_{index}_{i}"
                    )
                    scenario['condition'] = st.text_input(
                        "触发条件",
                        value=scenario['condition'],
                        key=f"condition_{index}_{i}",
                        placeholder="如：突破前高"
                    )
                
                with scenario_col2:
                    scenario['plan_entry'] = st.number_input(
                        "入场价",
                        value=scenario['plan_entry'],
                        key=f"scenario_entry_{index}_{i}",
                        format="%.2f"
                    )
                    scenario['probability'] = st.slider(
                        "发生概率",
                        min_value=0.0,
                        max_value=1.0,
                        value=scenario['probability'],
                        key=f"probability_{index}_{i}",
                        step=0.1
                    )
            
            if st.button("➕ 添加新情景", key=f"add_scenario_{index}"):
                form_data['scenarios'].append({
                    'scenario_name': f'计划 {len(form_data["scenarios"]) + 1}',
                    'condition': '',
                    'plan_entry': 0.0,
                    'plan_stop_loss': 0.0,
                    'plan_target': 0.0,
                    'plan_shares': 0,
                    'probability': 0.5
                })
                st.rerun()
        
    def auto_save_watchlist(self):
        try:
            # 保存到session state（页面刷新会丢失）
            st.session_state.watchlist_forms_autosaved = True
            
            # 可选：保存到浏览器本地存储（需要额外的库）
            # 或者保存到临时文件
            import json
            import os
            from datetime import datetime
            
            # 创建临时保存文件
            temp_file = "temp_watchlist.json"
            save_data = {
                "saved_at": datetime.now().isoformat(),
                "watchlist_forms": st.session_state.watchlist_forms,
                "current_date": self.current_date
            }
            
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            # 静默失败，不影响用户体验
            pass

    def load_autosaved_watchlist(self):
        """加载自动保存的watchlist数据"""
        try:
            temp_file = "temp_watchlist.json"
            if os.path.exists(temp_file):
                with open(temp_file, 'r', encoding='utf-8') as f:
                    saved_data = json.load(f)
                
                # 检查是否是当天的数据
                if saved_data.get('current_date') == self.current_date:
                    st.session_state.watchlist_forms = saved_data.get('watchlist_forms', [])
                    return True
        except:
            pass
        return False
    
    def save_current_day(self):
        """保存当前交易日数据"""
        self.db.save_trading_day(st.session_state.current_trading_day)

    def render_sponsor(self):
        """渲染赞助页面"""
        st.subheader("支持TradeGuardian的发展")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("""
            ### 💝 为什么需要您的支持？
            
            **TradeGuardian** 是一个完全免费的开源交易自律工具，但维护和开发需要投入大量时间精力：
            
            - 🔧 持续的功能优化和bug修复
            - 🚀 新特性的开发和测试  
            - 📱 用户体验的不断改进
            - 🛠️ 技术架构的维护升级
            
            ### 🌟 赞助方式
            
            **加密货币赞助：**
            ```
            BTC: bc1qxxxxxxxxxxxxxxx
            ETH: 0x71C7656EC7ab88b098defB751B7401B5f6d8976F
            USDT(ERC20): 0x71C7656EC7ab88b098defB751B7401B5f6d8976F
            ```
            
            **其他方式：**
            - 提交代码贡献
            - 反馈使用体验
            - 分享给更多交易者
            """)
        
        with col2:
            st.markdown("""
            ### 🎁 赞助者权益
            
            **赞助任意金额：**
            - 📧 优先技术支持
            - 🗳️ 功能投票权
            - 🔔 更新通知
            
            **赞助 $50+：**
            - 🎯 个性化功能定制
            - 💬 一对一使用指导
            - 👑 赞助者名单展示
            """)
            
            # 赞助者名单（示例）
            with st.expander("🎉 感谢以下赞助者"):
                st.write("""
                - **张三** - $100
                - **李四** - $50  
                - **王五** - $30
                - **匿名用户** - $20
                """)
    
        st.markdown("---")
        st.markdown("""
        > 💡 无论是否赞助，我们都承诺保持软件的**完全免费和开源**！
        > 
        > GitHub仓库: [https://github.com/your-repo/tradeguardian-pro](https://github.com/your-repo/tradeguardian-pro)
        """)

    def render_psychology_dashboard(self):
        """心理分析仪表盘"""
        
        trading_day = st.session_state.current_trading_day
        closed_trades = [t for t in trading_day.trades if t.status == "closed"]
        
        if not closed_trades:
            st.info("暂无交易数据用于心理分析")
            return
        
        # 安全地计算平均分
        valid_trades = [t for t in closed_trades if hasattr(t.psychology, 'discipline_score')]
        
        if not valid_trades:
            st.info("暂无心理分析数据")
            return
        
        # 心理评分趋势
        col1, col2, col3, col4 = st.columns(4)
        
        avg_discipline = sum(t.psychology.discipline_score for t in valid_trades) / len(valid_trades)
        avg_emotion = sum(t.psychology.emotion_control_score for t in valid_trades) / len(valid_trades)
        avg_confidence = sum(t.psychology.confidence_score for t in valid_trades) / len(valid_trades)
        avg_patience = sum(t.psychology.patience_score for t in valid_trades) / len(valid_trades)
        
        with col1:
            st.metric("纪律性", f"{avg_discipline:.1f}/10")
        with col2:
            st.metric("情绪控制", f"{avg_emotion:.1f}/10")
        with col3:
            st.metric("自信心", f"{avg_confidence:.1f}/10")
        with col4:
            st.metric("耐心度", f"{avg_patience:.1f}/10")
        
        # 心理标签统计
        tag_counts = {}
        for trade in valid_trades:
            # 安全访问 psychological_tags
            tags = getattr(trade.psychology, 'psychological_tags', [])
            if tags:
                for tag in tags:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        if tag_counts:
            st.write("**最常见的不良心理模式**")
            for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                st.write(f"• {tag}: {count}次")
        else:
            st.info("暂无心理标签数据")
        
        # 心理与绩效关联分析
        
        high_discipline = [t for t in valid_trades if t.psychology.discipline_score >= 7]
        low_discipline = [t for t in valid_trades if t.psychology.discipline_score <= 4]
        
        if high_discipline and low_discipline:
            high_win_rate = len([t for t in high_discipline if t.is_win]) / len(high_discipline)
            low_win_rate = len([t for t in low_discipline if t.is_win]) / len(low_discipline)
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("高纪律性胜率", f"{high_win_rate:.1%}")
            with col2:
                st.metric("低纪律性胜率", f"{low_win_rate:.1%}")

    def render_psychology_review(self, trade: Trade):
        """单笔交易心理复盘（安全版本）"""
        with st.expander(f"🧠 {trade.symbol} 心理分析", expanded=False):
            # 安全检查psychology对象
            if not hasattr(trade, 'psychology') or trade.psychology is None:
                trade.psychology = TradePsychology()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**心理状态评分**")
                scores = [
                    ("纪律性", getattr(trade.psychology, 'discipline_score', 5)),
                    ("情绪控制", getattr(trade.psychology, 'emotion_control_score', 5)),
                    ("自信心", getattr(trade.psychology, 'confidence_score', 5)),
                    ("耐心度", getattr(trade.psychology, 'patience_score', 5))
                ]
                
                for name, score in scores:
                    color = "green" if score >= 7 else "orange" if score >= 4 else "red"
                    st.write(f"{name}: <span style='color:{color}'>{'⭐' * score}</span>", 
                            unsafe_allow_html=True)
            
            with col2:
                # 安全访问心理标签
                tags = getattr(trade.psychology, 'psychological_tags', [])
                if tags:
                    st.write("**心理标签**")
                    for tag in tags:
                        st.write(f"• {tag}")
                
                # 安全访问心态记录
                pre_mindset = getattr(trade.psychology, 'pre_trade_mindset', "")
                if pre_mindset:
                    st.write("**交易前心态**")
                    st.info(pre_mindset)
            
            # 交易后心理反思
            if trade.status == "closed":
                current_reflection = getattr(trade.psychology, 'post_trade_reflection', "")
                reflection = st.text_area(
                    "心理反思：",
                    value=current_reflection,
                    placeholder="回顾本次交易中的心理变化、情绪波动、改进点...",
                    key=f"reflection_{trade.id}",
                    height=100
                )
                
                if st.button("保存心理反思", key=f"save_reflection_{trade.id}"):
                    trade.psychology.post_trade_reflection = reflection
                    self.save_current_day()
                    st.success("心理反思已保存")

    def run(self):
        """运行主应用"""
        st.set_page_config(
            page_title="TradeGuardian - 交易自律助手",
            page_icon="🎯",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        menu_option = self.render_sidebar()
        
        if menu_option == self.t("today_trading"):
            self.render_today_trading()
        elif menu_option == self.t("historical_review"):
            self.historical_review()
        elif menu_option == self.t("settings"):
            self.setup_risk_parameters()

    def render_today_trading(self):
            """渲染今日交易主界面"""
            if st.session_state.current_stage == "pre_market":
                self.pre_market_analysis()
            elif st.session_state.current_stage == "in_market":
                self.in_market_trading()
            elif st.session_state.current_stage == "post_market":
                self.post_market_review()
    
    def download_csv_template(self):
        import io
        import csv
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        writer.writerow(self.csv_template['columns'])
        # 写入示例数据
        writer.writerow(self.csv_template['example'])
        
        # 转换为bytes
        csv_bytes = output.getvalue().encode('utf-8')
        output.close()
        
        # 提供下载
        st.download_button(
            label="⬇️ 点击下载模板",
            data=csv_bytes,
            file_name="tradeguardian_watchlist_template.csv",
            mime="text/csv",
            key="download_template"
        )

    def process_csv_upload(self, uploaded_file):
        """处理CSV文件上传"""
        import io
        import csv
        import pandas as pd
        
        # 读取CSV文件
        df = pd.read_csv(uploaded_file)
        
        # 检查必要列
        required_columns = ['symbol', 'prev_close', 'plan_entry', 'plan_stop_loss', 'plan_target']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise ValueError(f"CSV文件缺少必要列: {', '.join(missing_columns)}")
        
        # 清空现有观察池表单
        st.session_state.watchlist_forms = [{} for _ in range(st.session_state.risk_settings.watchlist_size)]
        
        # 填充数据到观察池表单
        for i, row in df.iterrows():
            if i >= st.session_state.risk_settings.watchlist_size:
                break
                
            form_data = st.session_state.watchlist_forms[i]
            
            # 映射CSV列到表单字段
            mapping = {
                'symbol': 'symbol',
                'prev_close': 'prev_close', 
                'gap': 'gap',
                'relative_volume': 'relative_volume',
                'float_size': 'float_size',
                'news_catalyst': 'news_catalyst',
                'support1': 'support1',
                'support2': 'support2', 
                'resistance1': 'resistance1',
                'resistance2': 'resistance2',
                'plan_entry': 'plan_entry',
                'plan_stop_loss': 'plan_stop_loss',
                'plan_target': 'plan_target',
                'plan_shares': 'plan_shares'
            }
            
            for csv_col, form_field in mapping.items():
                if csv_col in df.columns and pd.notna(row[csv_col]):
                    form_data[form_field] = row[csv_col]

def main():
    """主函数"""
    try:
        db = TradingDatabase()
        db.init_database()
        
        app = TradeGuardianUI()
        app.run()
    except Exception as e:
        st.error(f"应用运行出错: {str(e)}")
        st.info("请刷新页面重试")
        
        import traceback
        with st.expander("错误详情"):
            st.code(traceback.format_exc())

if __name__ == "__main__":
    main()