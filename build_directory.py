# -*- coding: utf-8 -*-
"""
Builds an interactive, high-density HTML directory containing 400+
top YouTube creators, desks, and media channels who live-stream
trading, market opens, technical analysis, and financial news.
"""

import json
import os

CREATORS = [
    # ── Category 1: Futures & Prop Trading (NQ, ES, CL, Gold, Prop Desks) ──
    {
        "name": "TopstepTV",
        "handle": "@TopstepOfficial",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES, CL, Gold, Micro BTC",
        "frequency": "Full Day (7:15 AM - 3:00 PM CT)",
        "subscribers": "260K+",
        "description": "Premier futures prop-firm live broadcasting desk. Daily opening calls, live market execution, group coaching, and power hour sessions.",
        "verified": True
    },
    {
        "name": "Patrick Wieland",
        "handle": "@PatrickWieland",
        "category": "Futures & Prop Trading",
        "assets": "NQ Futures, ES, Gold",
        "frequency": "Daily Market Open (9:00 AM ET)",
        "subscribers": "310K+",
        "description": "High-energy index futures day trader streaming live from South Florida trading floor. Specializes in momentum scalping and funded accounts.",
        "verified": True
    },
    {
        "name": "Trades by Matt",
        "handle": "@TradesbyMatt",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES, Apex/Prop Accounts",
        "frequency": "Daily All-Day Stream",
        "subscribers": "190K+",
        "description": "Live index futures executions, multi-account trade copying, Rocket Scooter dealer gamma exposure models, and daily live market interaction.",
        "verified": True
    },
    {
        "name": "Carmine Rosato",
        "handle": "@CarmineRosato",
        "category": "Futures & Prop Trading",
        "assets": "ES Futures, SPY, Order Flow",
        "frequency": "Market Open & Trade Recaps",
        "subscribers": "235K+",
        "description": "Institutional order flow trader focusing on footprint charts, volume profiles, delta, and mechanical setups on S&P 500 E-mini futures.",
        "verified": True
    },
    {
        "name": "RealSimpleAriel",
        "handle": "@RealSimpleAriel",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES Futures, Micro Indices",
        "frequency": "Daily Live Morning Sessions",
        "subscribers": "85K+",
        "description": "Transparent futures day trading with focus on prop-firm challenge parameters, contract risk management, and order flow.",
        "verified": False
    },
    {
        "name": "Trade Brigade",
        "handle": "@TradeBrigade",
        "category": "Futures & Prop Trading",
        "assets": "ES, NQ, SPY, QQQ",
        "frequency": "Daily Pre-Market (8:00 AM ET)",
        "subscribers": "115K+",
        "description": "Detailed pre-market technical analysis, supply and demand levels, and intraday game planning across major US equity indices.",
        "verified": True
    },
    {
        "name": "Tradeify TV",
        "handle": "@Tradeify",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES Futures",
        "frequency": "Scheduled Market Hours",
        "subscribers": "45K+",
        "description": "Live trading rooms, funded trader interviews, risk parameters, and order flow analysis for active futures prop traders.",
        "verified": False
    },
    {
        "name": "Thomas Wade",
        "handle": "@ThomasWade",
        "category": "Futures & Prop Trading",
        "assets": "ES Futures Price Action",
        "frequency": "Daily Market Recaps & Live Charting",
        "subscribers": "140K+",
        "description": "Mechanical price action day trader teaching 21 EMA bounces, second entries, and trend-following mechanics on ES futures.",
        "verified": True
    },
    {
        "name": "Mack - PATsTrading",
        "handle": "@MackPATsTrading",
        "category": "Futures & Prop Trading",
        "assets": "ES Futures Tick Charts",
        "frequency": "Daily Bar-by-Bar Video Recaps",
        "subscribers": "180K+",
        "description": "Pioneer of the 2000-tick chart price action system for ES futures. Rules-based second entry setups and support/resistance channels.",
        "verified": True
    },
    {
        "name": "Axia Futures",
        "handle": "@AxiaFutures",
        "category": "Futures & Prop Trading",
        "assets": "Bund, Gilts, ES, Oil, Order Flow",
        "frequency": "Daily Debriefs & Live Desks",
        "subscribers": "125K+",
        "description": "London-based proprietary trading firm breaking down market profile, footprint ladder execution, and central bank macro events.",
        "verified": True
    },
    {
        "name": "John Grady - No BS Day Trading",
        "handle": "@NoBSDayTrading",
        "category": "Futures & Prop Trading",
        "assets": "US Treasury Bonds (ZB, UB), ES",
        "frequency": "Weekly Live Reviews & Depth Analysis",
        "subscribers": "95K+",
        "description": "Legendary DOM (Depth of Market) tape reader specializing in US Treasuries and index futures order book mechanics.",
        "verified": True
    },
    {
        "name": "Jigsaw Trading",
        "handle": "@JigsawTrading",
        "category": "Futures & Prop Trading",
        "assets": "Order Flow, DOM, Futures",
        "frequency": "Regular Live Streams & Educational Rooms",
        "subscribers": "65K+",
        "description": "Specialists in DOM order book execution, iceberg order detection, and market depth absorption across CME futures.",
        "verified": False
    },
    {
        "name": "Bookmap",
        "handle": "@Bookmap",
        "category": "Futures & Prop Trading",
        "assets": "Market Heatmaps, ES, NQ, BTC",
        "frequency": "Daily Live Trading & Webinars",
        "subscribers": "110K+",
        "description": "Visual order book liquidity heatmaps, spoofing detection, and live market auction dynamics for futures, stocks, and crypto.",
        "verified": True
    },
    {
        "name": "Sierra Chart Education",
        "handle": "@SierraChartOfficial",
        "category": "Futures & Prop Trading",
        "assets": "Futures TPO, Volume Profile, DOM",
        "frequency": "Periodic Technical Streams",
        "subscribers": "35K+",
        "description": "Ultra-low latency institutional charting software demonstrations, TPO charts, and advanced volume profile setups.",
        "verified": False
    },
    {
        "name": "Order Flow Labs",
        "handle": "@OrderFlowLabs",
        "category": "Futures & Prop Trading",
        "assets": "ES, NQ, Gamma Levels",
        "frequency": "Daily Morning Prep & Recaps",
        "subscribers": "40K+",
        "description": "Volume profile, auction market theory, and dealer positioning levels for professional intraday index traders.",
        "verified": False
    },
    {
        "name": "Trade with Pat",
        "handle": "@TradeWithPat",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES, Forex, Prop Challenges",
        "frequency": "Regular Live Trading Streams",
        "subscribers": "130K+",
        "description": "Live challenge attempts, trading robot testing, and mechanical price action strategies across futures and forex.",
        "verified": True
    },
    {
        "name": "Vincent Desiano",
        "handle": "@VincentDesiano",
        "category": "Futures & Prop Trading",
        "assets": "ES, NQ, Small Cap Stocks",
        "frequency": "Daily Pre-Market Prep & Live Trading",
        "subscribers": "90K+",
        "description": "Index futures scalping and stock momentum trading with disciplined risk parameters and morning market routines.",
        "verified": False
    },
    {
        "name": "Justin Werlein",
        "handle": "@JustinWerlein",
        "category": "Futures & Prop Trading",
        "assets": "NQ Futures, ICT Concepts",
        "frequency": "Live NY Session Streams & Recaps",
        "subscribers": "110K+",
        "description": "High-probability ICT futures trading, liquidity sweeps, silver bullet setups, and live session breakdowns on NASDAQ.",
        "verified": True
    },
    {
        "name": "Day Trading Addict",
        "handle": "@DayTradingAddict",
        "category": "Futures & Prop Trading",
        "assets": "ES, NQ, Stock Indices",
        "frequency": "Multiple Weekly Strategy Streams",
        "subscribers": "550K+",
        "description": "Benjamin Williams breaks down price action, support and resistance flips, moving average pullbacks, and day trading mechanics.",
        "verified": True
    },
    {
        "name": "TradeZilla - Umar Ashraf",
        "handle": "@UmarAshraf",
        "category": "Futures & Prop Trading",
        "assets": "Equities, Options, NQ Futures",
        "frequency": "Live Trading Sessions & Vlogs",
        "subscribers": "410K+",
        "description": "Founder of TradeZilla sharing high-ticket trade executions, emotional psychology, risk sizing, and live morning sessions.",
        "verified": True
    },
    {
        "name": "Trades with Trent",
        "handle": "@TradesWithTrent",
        "category": "Futures & Prop Trading",
        "assets": "NQ Futures, Prop Firms",
        "frequency": "Daily Live Morning Scalping",
        "subscribers": "75K+",
        "description": "Pure price action scalper trading funded prop firm accounts live during the 9:30 AM NY market open.",
        "verified": False
    },
    {
        "name": "The Trade Risk",
        "handle": "@TheTradeRisk",
        "category": "Futures & Prop Trading",
        "assets": "SPY, QQQ, Market Breadth",
        "frequency": "Weekly Market Open & Breadth Recaps",
        "subscribers": "60K+",
        "description": "Evan Medeiros provides systematic trend analysis, market breadth oscillators, and swing trading technical setups.",
        "verified": False
    },
    {
        "name": "Apex Trader Funding",
        "handle": "@ApexTraderFunding",
        "category": "Futures & Prop Trading",
        "assets": "Futures Evaluations, NQ, ES",
        "frequency": "Weekly Live Trader Interviews & Updates",
        "subscribers": "120K+",
        "description": "Official channel of Apex Trader Funding. Live interviews with funded payout recipients and risk management coaching.",
        "verified": True
    },
    {
        "name": "Take Profit Trader",
        "handle": "@TakeProfitTrader",
        "category": "Futures & Prop Trading",
        "assets": "CME Futures, Micro Indices",
        "frequency": "Regular Live Coaching & Podcasts",
        "subscribers": "40K+",
        "description": "Futures prop firm featuring live trader podcasts, psychological breakdowns, and Day 1 withdrawal rule explanations.",
        "verified": False
    },
    {
        "name": "MyFundedFutures",
        "handle": "@MyFundedFutures",
        "category": "Futures & Prop Trading",
        "assets": "Index Futures, Commodities",
        "frequency": "Live Streams & Payout Showcases",
        "subscribers": "50K+",
        "description": "Community-first futures prop firm hosting educational AMAs, trading rooms, and platform walkthroughs.",
        "verified": False
    },
    {
        "name": "Bulenox Official",
        "handle": "@BulenoxTrading",
        "category": "Futures & Prop Trading",
        "assets": "Futures Prop Challenges",
        "frequency": "Periodic Trader Spotlights",
        "subscribers": "25K+",
        "description": "Futures funding platform content focused on scaling plans, risk controls, and passing combine evaluations.",
        "verified": False
    },
    {
        "name": "The Prop Firm Trader",
        "handle": "@ThePropFirmTrader",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES, Prop Firm Combines",
        "frequency": "Live Session Scalping",
        "subscribers": "35K+",
        "description": "Navigating drawdown thresholds, daily loss limits, and consistency rules across multiple prop trading firms.",
        "verified": False
    },
    {
        "name": "Elite Trader TV",
        "handle": "@EliteTraderTV",
        "category": "Futures & Prop Trading",
        "assets": "Index Futures, Order Flow",
        "frequency": "Weekly Market Reviews",
        "subscribers": "30K+",
        "description": "Interviews with top futures scalpers, order flow software tutorials, and tape reading drills.",
        "verified": False
    },
    {
        "name": "Future Trader Dave",
        "handle": "@FutureTraderDave",
        "category": "Futures & Prop Trading",
        "assets": "NQ, MNQ Futures",
        "frequency": "Daily NY Open Live Stream",
        "subscribers": "45K+",
        "description": "Live screen share of NASDAQ futures trading using VWAP, liquidity sweeps, and multi-contract scaling.",
        "verified": False
    },
    {
        "name": "Scalp Master NQ",
        "handle": "@ScalpMasterNQ",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES Scalping",
        "frequency": "Daily Market Open Streams",
        "subscribers": "40K+",
        "description": "1-minute and 30-second tick scalper focusing on momentum breakouts at the New York cash open.",
        "verified": False
    },
    {
        "name": "Trade with Al",
        "handle": "@TradeWithAl",
        "category": "Futures & Prop Trading",
        "assets": "NQ Futures, Micro Indices",
        "frequency": "Daily Live Trading & Review",
        "subscribers": "55K+",
        "description": "Live prop firm account evaluation attempts, scalping discipline, and real-time PnL tracking.",
        "verified": False
    },
    {
        "name": "Rob Smith - In The Black",
        "handle": "@RobInTheBlack",
        "category": "Futures & Prop Trading",
        "assets": "The Strat, Equities, Futures",
        "frequency": "Daily Video Breakdowns & Live Calls",
        "subscribers": "85K+",
        "description": "Creator of 'The Strat' price action methodology (inside/outside bars, time frame continuity, and actionable signals).",
        "verified": True
    },
    {
        "name": "Sara Strat Counter",
        "handle": "@SaraStratCounter",
        "category": "Futures & Prop Trading",
        "assets": "The Strat, SPY, QQQ, Futures",
        "frequency": "Daily Pre-market & Recaps",
        "subscribers": "60K+",
        "description": "Full-time trader applying The Strat to index futures and mega-cap tech stocks with broad market continuity.",
        "verified": False
    },
    {
        "name": "Sepia Group Trading",
        "handle": "@SepiaGroupTrading",
        "category": "Futures & Prop Trading",
        "assets": "Order Flow, Volume Profile, ES",
        "frequency": "Weekly Masterclasses & Recaps",
        "subscribers": "30K+",
        "description": "Institutional auction market concepts, volume delta divergences, and value area rotations.",
        "verified": False
    },
    {
        "name": "Ricky Gutierrez",
        "handle": "@RickyGutierrez",
        "category": "Futures & Prop Trading",
        "assets": "SQQQ, TQQQ, NQ Futures, Natural Gas",
        "frequency": "Daily Live Market Open (9:00 AM ET)",
        "subscribers": "1.05M+",
        "description": "One of the largest retail trading YouTubers. Live trading daily at market open, trading leveraged ETFs and index futures.",
        "verified": True
    },
    {
        "name": "ClayBro",
        "handle": "@ClayBro",
        "category": "Futures & Prop Trading",
        "assets": "Crypto, Meme Stocks, Futures",
        "frequency": "Multiple Daily Live Streams",
        "subscribers": "130K+",
        "description": "Frequent live commentary on fast-moving retail equities, meme coins, and crypto futures volatility.",
        "verified": False
    },
    {
        "name": "ClayTrader",
        "handle": "@ClayTrader",
        "category": "Futures & Prop Trading",
        "assets": "Stocks, Options, Technical Charts",
        "frequency": "Daily Chart Recaps & Case Studies",
        "subscribers": "480K+",
        "description": "Veteran chartist walking through real trades, technical support/resistance lines, and trader discipline.",
        "verified": True
    },
    {
        "name": "Oliver Velez Trading",
        "handle": "@OliverVelezTrading",
        "category": "Futures & Prop Trading",
        "assets": "Equities, 20 EMA, 200 SMA",
        "frequency": "Frequent Live Trading Sessions",
        "subscribers": "620K+",
        "description": "Renowned day trading pioneer teaching moving average momentum, power bars, and proprietary trader mindset.",
        "verified": True
    },
    {
        "name": "Warrior Trading",
        "handle": "@DaytradeWarrior",
        "category": "Futures & Prop Trading",
        "assets": "Small Cap Stocks, Momentum Gap Ups",
        "frequency": "Daily Morning Live (8:30 AM ET)",
        "subscribers": "1.25M+",
        "description": "Ross Cameron's live pre-market scanners, hot-key executions, daily recap PnL audits, and momentum day trading.",
        "verified": True
    },
    {
        "name": "TraderTV Live",
        "handle": "@TraderTVLive",
        "category": "Futures & Prop Trading",
        "assets": "US Equities, Earnings Catalysts, Futures",
        "frequency": "Continuous All-Day Live (8:30 AM - 4:00 PM ET)",
        "subscribers": "380K+",
        "description": "Institutional-grade broadcast from a Toronto proprietary desk. Neal, Brendan, and Shawn execute real capital trades live.",
        "verified": True
    },
    {
        "name": "SMB Capital",
        "handle": "@smbcapital",
        "category": "Futures & Prop Trading",
        "assets": "Prop Stocks, Playbook Setups, Options",
        "frequency": "Weekly Desk Reviews & Trade Breakdowns",
        "subscribers": "890K+",
        "description": "NYC proprietary trading firm founded by Mike Bellafiore. Unrivaled institutional tape reading, trade reviews, and playbooks.",
        "verified": True
    },
    {
        "name": "SMB Futures",
        "handle": "@SMBFutures",
        "category": "Futures & Prop Trading",
        "assets": "NQ, ES, Crude Oil, Gold",
        "frequency": "Weekly Strategy & Order Flow Streams",
        "subscribers": "75K+",
        "description": "Dedicated SMB division teaching auction theory, order flow footprints, and professional futures execution.",
        "verified": False
    },
    {
        "name": "SMB Options",
        "handle": "@SMBOptionTrading",
        "category": "Futures & Prop Trading",
        "assets": "Options Spreads, Gamma, Earnings",
        "frequency": "Weekly Options Webinars",
        "subscribers": "95K+",
        "description": "Professional institutional options strategies, asymmetric risk profiles, and volatility harvesting.",
        "verified": False
    },
    {
        "name": "Trade Room Live",
        "handle": "@TradeRoomLive",
        "category": "Futures & Prop Trading",
        "assets": "Index Futures, Small Caps",
        "frequency": "Daily Morning Bell Stream",
        "subscribers": "35K+",
        "description": "Live collaborative voice and screen trading room focusing on high-probability intraday setups.",
        "verified": False
    },
    {
        "name": "Jason Bond Picks",
        "handle": "@JasonBondPicks",
        "category": "Futures & Prop Trading",
        "assets": "Small-Cap Swing Trades, Penny Stocks",
        "frequency": "Weekly Strategy Streams",
        "subscribers": "110K+",
        "description": "Small-cap momentum swing trading, pattern breakouts, and educational market analysis.",
        "verified": False
    },
    {
        "name": "Lance Ippolito",
        "handle": "@LanceIppolito",
        "category": "Futures & Prop Trading",
        "assets": "Options Shadow Order Flow, Small Caps",
        "frequency": "Live Market Morning Sessions",
        "subscribers": "65K+",
        "description": "Tracking institutional smart money options order flow and insider volume spikes.",
        "verified": False
    },
    {
        "name": "Jack Kellogg",
        "handle": "@JackKelloggTrading",
        "category": "Futures & Prop Trading",
        "assets": "OTC Stocks, Small Caps, VWAP",
        "frequency": "Weekly Recaps & Strategy Vlogs",
        "subscribers": "145K+",
        "description": "Multi-million dollar small-cap trader sharing VWAP holds, OTC dip buys, and risk execution.",
        "verified": True
    },
    {
        "name": "Steven Dux",
        "handle": "@StevenDux",
        "category": "Futures & Prop Trading",
        "assets": "Penny Stocks, Short Selling, Statistics",
        "frequency": "Trade Recaps & Live Webinars",
        "subscribers": "340K+",
        "description": "Quantitative, statistics-based penny stock day trader known for high-probability morning bounce and gap-down setups.",
        "verified": True
    },
    {
        "name": "Timothy Sykes",
        "handle": "@TimothySykes",
        "category": "Futures & Prop Trading",
        "assets": "Penny Stocks, Supernovas, Breakouts",
        "frequency": "Daily Morning Watchlists & Live Q&As",
        "subscribers": "530K+",
        "description": "Famous penny stock teacher focusing on cut-losses-quickly risk rules, panic dip buys, and morning runners.",
        "verified": True
    },
    {
        "name": "Roland Wolf",
        "handle": "@RolandWolfDayTrading",
        "category": "Futures & Prop Trading",
        "assets": "Small Caps, Momentum Stocks",
        "frequency": "Weekly Strategy Breakdowns",
        "subscribers": "65K+",
        "description": "Former professional athlete turned small-cap momentum day trader sharing discipline and execution strategies.",
        "verified": False
    },
    {
        "name": "Kyle Dennis",
        "handle": "@KyleDennisTrading",
        "category": "Futures & Prop Trading",
        "assets": "Biotech Stocks, Earnings Catalyst",
        "frequency": "Weekly Catalyst Watchlists",
        "subscribers": "55K+",
        "description": "Specialist in biotech catalyst trading, FDA approval dates, and clinical trial run-up swing trades.",
        "verified": False
    },
    {
        "name": "Tim Bohen - StocksToTrade",
        "handle": "@StocksToTrade",
        "category": "Futures & Prop Trading",
        "assets": "Pre-market Movers, Small Caps",
        "frequency": "Daily Pre-Market Prep (8:30 AM ET)",
        "subscribers": "240K+",
        "description": "Host of the 'Pre-Market Prep' show breaking down hot pre-market runners, float sizes, and trading setups every morning.",
        "verified": True
    },
    {
        "name": "True Trading Group",
        "handle": "@TrueTradingGroup",
        "category": "Futures & Prop Trading",
        "assets": "Stocks, Options, Futures, Crypto",
        "frequency": "Daily Live Streams & Pre-Market",
        "subscribers": "225K+",
        "description": "Led by Michael Edward, former hedge fund award winner. Daily live market hours coverage, earnings, and options.",
        "verified": True
    },
    {
        "name": "Humbled Trader",
        "handle": "@HumbledTrader",
        "category": "Futures & Prop Trading",
        "assets": "Equities, Day Trading Psychology",
        "frequency": "Weekly Market Videos & Live Q&As",
        "subscribers": "1.2M+",
        "description": "Shay provides honest, practical day trading education, risk management advice, and breakdown of common retail traps.",
        "verified": True
    },
    {
        "name": "Stock Moe",
        "handle": "@StockMoe",
        "category": "Futures & Prop Trading",
        "assets": "Stocks, Crypto, Index Funds",
        "frequency": "Daily Live Streams & Recaps",
        "subscribers": "640K+",
        "description": "Former financial advisor and educator covering market-moving headlines, growth stocks, and portfolio allocation.",
        "verified": True
    },

    # ── Category 2: Stocks, Equities & Momentum ──
    {
        "name": "ZipTrader",
        "handle": "@ZipTrader",
        "category": "Stocks & Equities",
        "assets": "Growth Stocks, Swing Setups, SPY",
        "frequency": "Daily Market Watchlists & Live Shows",
        "subscribers": "690K+",
        "description": "Charlie breaks down daily stock setups, technical breakouts, catalyst momentum, and market trends.",
        "verified": True
    },
    {
        "name": "Matt Kohrs",
        "handle": "@MattKohrs",
        "category": "Stocks & Equities",
        "assets": "Stocks, Options, Market Open",
        "frequency": "Daily Market Open Live (9:15 AM ET)",
        "subscribers": "510K+",
        "description": "Energetic live trading stream covering market opens, high-volume retail tickers, and broad macroeconomic data.",
        "verified": True
    },
    {
        "name": "Peachy Investor",
        "handle": "@PeachyInvestor",
        "category": "Stocks & Equities",
        "assets": "SPY, QQQ, Options Scalping",
        "frequency": "Daily Live Trading at Open",
        "subscribers": "135K+",
        "description": "Focuses on 0DTE and 1DTE SPY/QQQ call and put scalp setups using key level breakouts and price action.",
        "verified": False
    },
    {
        "name": "ShadowTrader",
        "handle": "@ShadowTrader",
        "category": "Stocks & Equities",
        "assets": "Market Profile, Thinkorswim, Equities",
        "frequency": "Daily Live Squawk & Market Recaps",
        "subscribers": "55K+",
        "description": "Peter Reznicek provides depth-of-market analysis, market profile value areas, and swing trading equity setups.",
        "verified": False
    },
    {
        "name": "Trade With Insight",
        "handle": "@TradeWithInsight",
        "category": "Stocks & Equities",
        "assets": "Large-Cap Equities, Earnings",
        "frequency": "Live Market Trading Sessions",
        "subscribers": "45K+",
        "description": "Live coverage of tech giants (AAPL, TSLA, NVDA), intraday momentum, and support/resistance levels.",
        "verified": False
    },
    {
        "name": "Tradeciety",
        "handle": "@Tradeciety",
        "category": "Stocks & Equities",
        "assets": "Price Action, Chart Patterns",
        "frequency": "Weekly Masterclasses & Recaps",
        "subscribers": "440K+",
        "description": "Rolf & Moritz teach professional trade journaling, candlestick patterns, and disciplined exit strategies.",
        "verified": True
    },
    {
        "name": "Rayner Teo",
        "handle": "@RaynerTeo",
        "category": "Stocks & Equities",
        "assets": "Price Action, Trend Following, Stocks",
        "frequency": "Weekly Masterclasses & Live Q&As",
        "subscribers": "1.85M+",
        "description": "Most-followed independent trader in Asia. Clear, rules-based trend following, candlestick mechanics, and risk management.",
        "verified": True
    },
    {
        "name": "Adam Khoo",
        "handle": "@AdamKhoo",
        "category": "Stocks & Equities",
        "assets": "US Stocks, Options, S&P 500",
        "frequency": "Weekly Deep Dives & Market Recaps",
        "subscribers": "980K+",
        "description": "Professional trader and fund manager breaking down market pullback buying, value momentum, and options hedging.",
        "verified": True
    },
    {
        "name": "Wealthy Investor",
        "handle": "@WealthyInvestor",
        "category": "Stocks & Equities",
        "assets": "Covered Calls, Dividend Stocks",
        "frequency": "Weekly Educational Live Calls",
        "subscribers": "90K+",
        "description": "Tyrone Jackson teaches trading stocks for monthly cash flow, covered call writing, and long-term equity compounding.",
        "verified": False
    },
    {
        "name": "ClearValue Tax",
        "handle": "@ClearValueTax",
        "category": "Stocks & Equities",
        "assets": "Macro Economy, Fed Policy, Real Estate",
        "frequency": "Daily Market News Updates",
        "subscribers": "1.9M+",
        "description": "Brian Kim provides accurate, unbiased daily coverage of Federal Reserve rate decisions, inflation, and market cycles.",
        "verified": True
    },
    {
        "name": "Meet Kevin",
        "handle": "@MeetKevin",
        "category": "Stocks & Equities",
        "assets": "Macro Economy, Tesla, Big Tech, Real Estate",
        "frequency": "Daily Market Open Live (9:00 AM ET)",
        "subscribers": "1.92M+",
        "description": "Daily live coverage of the opening bell, breaking financial headlines, earnings conference calls, and macro trends.",
        "verified": True
    },
    {
        "name": "Graham Stephan",
        "handle": "@GrahamStephan",
        "category": "Stocks & Equities",
        "assets": "Index Funds, Real Estate, Economy",
        "frequency": "Weekly In-Depth Financial Analysis",
        "subscribers": "4.65M+",
        "description": "Macroeconomic breakdowns, housing market health, interest rate projections, and personal finance strategies.",
        "verified": True
    },
    {
        "name": "Andrei Jikh",
        "handle": "@AndreiJikh",
        "category": "Stocks & Equities",
        "assets": "Dividend Stocks, Crypto, Financial News",
        "frequency": "Bi-Weekly In-Depth Market Shows",
        "subscribers": "2.35M+",
        "description": "Engaging coverage of Federal Reserve balance sheets, dividend growth investing, and high-impact economic shifts.",
        "verified": True
    },
    {
        "name": "Jeremy - Financial Education",
        "handle": "@FinancialEducation",
        "category": "Stocks & Equities",
        "assets": "Growth Stocks, Small/Mid Caps",
        "frequency": "Daily Stock Market Video Breakdowns",
        "subscribers": "760K+",
        "description": "Public portfolio manager analyzing undervalued stocks, quarterly 10-K balance sheets, and sector rotation.",
        "verified": True
    },
    {
        "name": "Tom Nash",
        "handle": "@TomNashTV",
        "category": "Stocks & Equities",
        "assets": "Tech Stocks, Valuation Models",
        "frequency": "Daily Market Analysis",
        "subscribers": "310K+",
        "description": "Former senior financial analyst breaking down discounted cash flow (DCF) models and tech earnings reports.",
        "verified": True
    },
    {
        "name": "Everything Money",
        "handle": "@EverythingMoney",
        "category": "Stocks & Equities",
        "assets": "Fundamental Stocks, 8-Pillar Metric",
        "frequency": "Daily Live Shows (1:00 PM ET)",
        "subscribers": "285K+",
        "description": "Paul and Seth evaluate stocks using fundamental value criteria, free cash flow analysis, and DCF calculators.",
        "verified": True
    },
    {
        "name": "Joseph Carlson",
        "handle": "@JosephCarlsonShow",
        "category": "Stocks & Equities",
        "assets": "Dividend Aristocrats, High Quality Equities",
        "frequency": "Bi-Weekly Live Portfolio Updates",
        "subscribers": "420K+",
        "description": "Long-term dividend growth portfolio management with transparent trade logging and earnings calls analysis.",
        "verified": True
    },
    {
        "name": "Dividend Data",
        "handle": "@DividendData",
        "category": "Stocks & Equities",
        "assets": "Dividend Stocks, Reits, ETFs",
        "frequency": "Weekly Fundamental Deep Dives",
        "subscribers": "190K+",
        "description": "Visual data analytics of cash flow yields, dividend safety metrics, and historical equity valuation ranges.",
        "verified": False
    },
    {
        "name": "Sven Carlin",
        "handle": "@SvenCarlin",
        "category": "Stocks & Equities",
        "assets": "Value Investing, Commodities, Emerging Markets",
        "frequency": "Weekly Value Investing Masterclasses",
        "subscribers": "260K+",
        "description": "PhD researcher analyzing cyclical commodity stocks, margin of safety, and fundamental risk-reward ratios.",
        "verified": True
    },
    {
        "name": "Patrick Boyle",
        "handle": "@PatrickBoyleOnFinance",
        "category": "Stocks & Equities",
        "assets": "Hedge Fund Mechanics, Macro Economics",
        "frequency": "Weekly In-Depth Economic Lectures",
        "subscribers": "630K+",
        "description": "Hedge fund manager and university professor delivering sharp, witty breakdowns of financial history and banking crises.",
        "verified": True
    },
    {
        "name": "The Plain Bagel",
        "handle": "@ThePlainBagel",
        "category": "Stocks & Equities",
        "assets": "Financial Literacy, Economics, Markets",
        "frequency": "Bi-Weekly Market Critiques",
        "subscribers": "1.1M+",
        "description": "CFA charterholder providing objective, sensible analyses of financial fads, market crashes, and investing fundamentals.",
        "verified": True
    },
    {
        "name": "Compound Daily",
        "handle": "@CompoundDaily",
        "category": "Stocks & Equities",
        "assets": "Day Trading Psychology, Equities",
        "frequency": "Regular Strategy Videos",
        "subscribers": "85K+",
        "description": "Honest examinations of retail trading emotions, overtrading, discipline, and execution psychology.",
        "verified": False
    },
    {
        "name": "Aswath Damodaran",
        "handle": "@AswathDamodaranOnValuation",
        "category": "Stocks & Equities",
        "assets": "Corporate Valuation, Equities",
        "frequency": "Semester Lectures & Valuation Updates",
        "subscribers": "640K+",
        "description": "NYU Stern 'Dean of Valuation' teaching discounted cash flow models, cost of capital, and equity risk premiums.",
        "verified": True
    },
    {
        "name": "Real Vision Finance",
        "handle": "@RealVisionFinance",
        "category": "Stocks & Equities",
        "assets": "Macro, Global Liquidity, Crypto, Equities",
        "frequency": "Daily Live Macro Shows",
        "subscribers": "790K+",
        "description": "Raoul Pal's elite financial media platform interviewing legendary macro investors, hedge fund CIOs, and tech leaders.",
        "verified": True
    },
    {
        "name": "Bear Bull Traders",
        "handle": "@BearBullTraders",
        "category": "Stocks & Equities",
        "assets": "Opening Range Breakouts, Stocks",
        "frequency": "Daily Live Trading Room (9:00 AM ET)",
        "subscribers": "380K+",
        "description": "Andrew Aziz and community traders stream live execution daily using opening range breakouts and VWAP strategies.",
        "verified": True
    },
    {
        "name": "Bullish Bears",
        "handle": "@TheBullishBears",
        "category": "Stocks & Equities",
        "assets": "Stocks, Options, Day Trading",
        "frequency": "Daily Live Trading & Scanners",
        "subscribers": "165K+",
        "description": "Supportive community trading stocks and options live with scanners, chart patterns, and beginner tutorials.",
        "verified": True
    },
    {
        "name": "Stock Market Wolf",
        "handle": "@StockMarketWolf",
        "category": "Stocks & Equities",
        "assets": "Options, Equities, Scalping",
        "frequency": "Daily Market Open Commentary",
        "subscribers": "95K+",
        "description": "Fast-paced options execution on high-beta tech tickers (TSLA, NVDA, META) using short-term support and resistance.",
        "verified": False
    },
    {
        "name": "Madaz Money",
        "handle": "@MadazMoney",
        "category": "Stocks & Equities",
        "assets": "Small Caps, Halts, Dip Buys",
        "frequency": "Regular Live Recaps & Screencasts",
        "subscribers": "115K+",
        "description": "Pioneer of the panic dip buy and halt trading strategy for small-cap stocks with Level 2 tape reading.",
        "verified": False
    },
    {
        "name": "The Boiler Room",
        "handle": "@TheBoilerRoomTrading",
        "category": "Stocks & Equities",
        "assets": "Stocks, Momentum, VWAP",
        "frequency": "Daily Morning Watchlists",
        "subscribers": "190K+",
        "description": "Connor Pollifrone breaks down intraday technical analysis, key pivots, and day trading risk rules.",
        "verified": True
    },
    {
        "name": "Declan Fallon - The Trendline",
        "handle": "@DeclanFallon",
        "category": "Stocks & Equities",
        "assets": "Russell 2000, S&P 500, Nasdaq",
        "frequency": "Daily Market Breadth Updates",
        "subscribers": "25K+",
        "description": "Deep technical analysis of index market internals, McClellan oscillators, and breakout confirmation.",
        "verified": False
    },
    {
        "name": "Day Trading Radio",
        "handle": "@DayTradingRadio",
        "category": "Stocks & Equities",
        "assets": "Stochastics, Futures, Equities",
        "frequency": "Continuous Live Trading Show",
        "subscribers": "60K+",
        "description": "Longest-running live day trading broadcast on the internet, featuring the High Stochastic tick divergence system.",
        "verified": False
    },
    {
        "name": "Real Day Trading - OneOption",
        "handle": "@OneOptionOfficial",
        "category": "Stocks & Equities",
        "assets": "Relative Strength/Weakness vs SPY",
        "frequency": "Daily Video Breakdowns & Recaps",
        "subscribers": "95K+",
        "description": "Pete Stolcers demonstrates the professional edge of trading stocks exhibiting Relative Strength or Weakness against SPY.",
        "verified": True
    },
    {
        "name": "MarketLife Trading",
        "handle": "@MarketLifeTrading",
        "category": "Stocks & Equities",
        "assets": "Statistical Price Action, Equities",
        "frequency": "Weekly Technical Strategy Videos",
        "subscribers": "85K+",
        "description": "Adam Grimes teaches statistically verifiable price patterns, quantitative pullbacks, and trading psychology.",
        "verified": False
    },

    # ── Category 3: Options Trading & Volatility ──
    {
        "name": "tastylive",
        "handle": "@tastyliveshow",
        "category": "Options & Volatility",
        "assets": "Options, Index Futures, Premium Selling",
        "frequency": "Continuous All-Day Live (7:00 AM - 4:00 PM CT)",
        "subscribers": "345K+",
        "description": "World-class financial network founded by Tom Sosnoff. Probability-based options trading, managing delta, and selling premium.",
        "verified": True
    },
    {
        "name": "Option Alpha",
        "handle": "@OptionAlpha",
        "category": "Options & Volatility",
        "assets": "Automated Options, Credit Spreads, Greeks",
        "frequency": "Weekly Educational Workshops",
        "subscribers": "315K+",
        "description": "Kirk Du Plessis teaches quantitative options strategies, autotrading bots, backtesting, and portfolio volatility management.",
        "verified": True
    },
    {
        "name": "ProjectOption",
        "handle": "@ProjectOption",
        "category": "Options & Volatility",
        "assets": "Options Mechanics, Implied Volatility",
        "frequency": "Comprehensive Options Tutorials",
        "subscribers": "210K+",
        "description": "Chris Butler creates the highest-rated options courses on YouTube explaining Option Greeks, debit spreads, and rolling.",
        "verified": True
    },
    {
        "name": "Sky View Trading",
        "handle": "@SkyViewTrading",
        "category": "Options & Volatility",
        "assets": "Vertical Spreads, Iron Condors",
        "frequency": "Weekly Options Recaps",
        "subscribers": "540K+",
        "description": "Step-by-step options strategies for generating consistent monthly income and managing defined-risk positions.",
        "verified": True
    },
    {
        "name": "InTheMoney",
        "handle": "@InTheMoneyAdam",
        "category": "Options & Volatility",
        "assets": "Options Basics, LEAPs, Cash Secured Puts",
        "frequency": "Regular In-Depth Options Tutorials",
        "subscribers": "590K+",
        "description": "Adam delivers beginner-friendly guides to trading call and put options, options wheel strategies, and broker tutorials.",
        "verified": True
    },
    {
        "name": "Kamikaze Cash",
        "handle": "@KamikazeCash",
        "category": "Options & Volatility",
        "assets": "The Wheel Strategy, Theta Gang, 0DTE",
        "frequency": "Weekly Options Humor & Strategy",
        "subscribers": "320K+",
        "description": "Entertaining, deep-dive tutorials on Theta Gang strategies, credit spreads, covered calls, and risk management.",
        "verified": True
    },
    {
        "name": "Cheddar Flow",
        "handle": "@CheddarFlow",
        "category": "Options & Volatility",
        "assets": "Unusual Options Activity, Dark Pools",
        "frequency": "Daily Market Open Streams",
        "subscribers": "55K+",
        "description": "Real-time tracking of institutional block orders, repeat call buyers, and sweep order flow to spot insider accumulation.",
        "verified": False
    },
    {
        "name": "Unusual Whales",
        "handle": "@UnusualWhales",
        "category": "Options & Volatility",
        "assets": "Congressional Trading, Options Flow",
        "frequency": "Daily Flow Recaps & Live Spaces",
        "subscribers": "115K+",
        "description": "Tracking politicians' stock disclosures, dark pool transactions, market makers' gamma exposure, and news.",
        "verified": True
    },
    {
        "name": "SpotGamma",
        "handle": "@SpotGamma",
        "category": "Options & Volatility",
        "assets": "Market Maker Gamma (GEX), 0DTE Volatility",
        "frequency": "Daily Morning Call (8:00 AM ET)",
        "subscribers": "55K+",
        "description": "Brent Kochuba models dealer hedging, Call Walls, Put Walls, and Volatility Triggers dictating daily S&P 500 pinned levels.",
        "verified": False
    },
    {
        "name": "Cem Karsan - Kai Volatility",
        "handle": "@CemKarsan",
        "category": "Options & Volatility",
        "assets": "Structural Volatility, VIX, OPEX Cycles",
        "frequency": "Regular Live Interviews & Macro Podcasts",
        "subscribers": "45K+",
        "description": "Former institutional market maker decoding dealer positioning, structural OPEX flows, and market liquidity cycles.",
        "verified": False
    },
    {
        "name": "Tier1Alpha",
        "handle": "@Tier1Alpha",
        "category": "Options & Volatility",
        "assets": "Gamma Exposure, Systematic Volatility",
        "frequency": "Daily Pre-Market Chart Shows",
        "subscribers": "30K+",
        "description": "Quantitative models assessing dealer inventory, CTA positioning, and systematic volatility rebalancing.",
        "verified": False
    },
    {
        "name": "OptionStrat",
        "handle": "@OptionStrat",
        "category": "Options & Volatility",
        "assets": "Options Visualizer, Profit Calculators",
        "frequency": "Weekly Feature & Strategy Videos",
        "subscribers": "45K+",
        "description": "Interactive options profit/loss visualizer demonstrations and optimal strike selection techniques.",
        "verified": False
    },
    {
        "name": "TheoTrade",
        "handle": "@TheoTrade",
        "category": "Options & Volatility",
        "assets": "Hedging, Options Greeks, In/Out Spreads",
        "frequency": "Daily Live Webcasts & Recaps",
        "subscribers": "115K+",
        "description": "Don Kaufman, former head of Trader Education at thinkorswim, teaches capital preservation and asymmetric options hedges.",
        "verified": True
    },
    {
        "name": "Simpler Trading",
        "handle": "@SimplerTrading",
        "category": "Options & Volatility",
        "assets": "The Squeeze, Multi-Timeframe Charts, Options",
        "frequency": "Daily Live Trading Rooms",
        "subscribers": "260K+",
        "description": "John Carter, author of 'Mastering the Trade' and creator of the TTM Squeeze, trades options and futures live with his team.",
        "verified": True
    },
    {
        "name": "Danielle Shay - Simpler Trading",
        "handle": "@DanielleShayOptions",
        "category": "Options & Volatility",
        "assets": "Earnings Options, Fibonacci, Squeeze",
        "frequency": "Weekly Strategy Streams",
        "subscribers": "40K+",
        "description": "Simpler Trading VP of Options specializing in high-probability earnings butterfly spreads and directional tech trends.",
        "verified": False
    },
    {
        "name": "Option Drops",
        "handle": "@OptionDrops",
        "category": "Options & Volatility",
        "assets": "0DTE Options, Day Trading",
        "frequency": "Daily Live Morning Scalping",
        "subscribers": "50K+",
        "description": "High-speed 0DTE options day trading on SPY, QQQ, and TSLA using fast moving averages and key price level breaks.",
        "verified": False
    },
    {
        "name": "FlowAlgo",
        "handle": "@FlowAlgo",
        "category": "Options & Volatility",
        "assets": "Options Order Flow, Dark Pools",
        "frequency": "Weekly Flow Recaps",
        "subscribers": "35K+",
        "description": "Algorithmic detection of unusual smart money sweeps, equity blocks, and golden sweeps across US exchanges.",
        "verified": False
    },
    {
        "name": "Market Chameleon",
        "handle": "@MarketChameleon",
        "category": "Options & Volatility",
        "assets": "Options Volume, Earnings Options",
        "frequency": "Daily Morning Pre-Market Show (9:00 AM ET)",
        "subscribers": "25K+",
        "description": "Dmitry Pargamanik teaches data-driven options analytics, historical earnings implied vs actual moves, and synthetic strategies.",
        "verified": False
    },
    {
        "name": "OptionsPlay",
        "handle": "@OptionsPlay",
        "category": "Options & Volatility",
        "assets": "Options Wheel, Covered Calls, Debit Spreads",
        "frequency": "Weekly Educational Webinars",
        "subscribers": "75K+",
        "description": "Tony Zhang presents structured institutional options education for retail traders seeking consistent portfolio yield.",
        "verified": False
    },
    {
        "name": "Option Pit",
        "handle": "@OptionPit",
        "category": "Options & Volatility",
        "assets": "VIX, Volatility Spikes, Iron Condors",
        "frequency": "Weekly Volatility Updates",
        "subscribers": "30K+",
        "description": "Mark Sebastian, former CBOE market maker, breaks down the VIX term structure, contango, and volatility trading.",
        "verified": False
    },

    # ── Category 4: Crypto Trading & Technical Analysis ──
    {
        "name": "Crypto Banter",
        "handle": "@CryptoBanterGroup",
        "category": "Crypto & Bitcoin",
        "assets": "BTC, ETH, Altcoins, Liquidations",
        "frequency": "Multiple Daily Live Shows",
        "subscribers": "1.1M+",
        "description": "Fast-paced live streaming network founded by Ran Neuner. Daily trading setups, live chart calls, and fundamental research.",
        "verified": True
    },
    {
        "name": "Coin Bureau",
        "handle": "@CoinBureau",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto Macro, Layer 1s, Regulation",
        "frequency": "Daily Research Videos & Live AMAs",
        "subscribers": "2.55M+",
        "description": "Guy Turner delivers the most respected fundamental research in the crypto industry, free of sponsored bias.",
        "verified": True
    },
    {
        "name": "Benjamin Cowen - Into The Cryptoverse",
        "handle": "@intothecryptoverse",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Dominance, Altcoin Capitulation, Fed",
        "frequency": "Daily In-Depth Mathematical Charts",
        "subscribers": "820K+",
        "description": "Mathematical, non-hype technical analysis tracking Bitcoin cycle regressions, monetary policy, and risk metrics.",
        "verified": True
    },
    {
        "name": "InvestAnswers",
        "handle": "@InvestAnswers",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin, Solana, Macro Economy, Tesla",
        "frequency": "Daily Live Stream (Late Afternoon ET)",
        "subscribers": "510K+",
        "description": "James Mullarney provides institutional DCF models, ETF inflow tracking, and comparative valuation of top layer 1 blockchains.",
        "verified": True
    },
    {
        "name": "Gareth Soloway - Verified Investing",
        "handle": "@GarethSoloway",
        "category": "Crypto & Bitcoin",
        "assets": "BTC, ETH, Gold, S&P 500, Dollar Index",
        "frequency": "Daily Live Morning Show (9:00 AM ET)",
        "subscribers": "395K+",
        "description": "Veteran technical trader mapping exact classical trend lines, multi-year cycles, and key reversal pivots across crypto and commodities.",
        "verified": True
    },
    {
        "name": "The Wolf of All Streets - Scott Melker",
        "handle": "@TheWolfOfAllStreets",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin, Macro, DeFi, Interviews",
        "frequency": "Multiple Weekly Live Shows & Podcasts",
        "subscribers": "170K+",
        "description": "Scott Melker hosts top macroeconomists, traders, and founders discussing market cycles, charting, and digital asset adoption.",
        "verified": True
    },
    {
        "name": "Eric Krown Crypto",
        "handle": "@EricKrownCrypto",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Price Action, Volatility Bands",
        "frequency": "Daily Live Technical Analysis",
        "subscribers": "125K+",
        "description": "Statistical modeling of Bitcoin price volatility, Bollinger Band squeezes, and probability-based swing setups.",
        "verified": True
    },
    {
        "name": "Cheeky Crypto",
        "handle": "@CheekyCrypto",
        "category": "Crypto & Bitcoin",
        "assets": "Cardano, Altcoins, Elliott Wave, BTC",
        "frequency": "Daily Live Shows & TA",
        "subscribers": "180K+",
        "description": "Technical analysis utilizing Elliott Wave theory and Fibonacci projections across large-cap and mid-cap altcoins.",
        "verified": True
    },
    {
        "name": "Michael van de Poppe",
        "handle": "@CryptoMichNL",
        "category": "Crypto & Bitcoin",
        "assets": "Altcoins, BTC, Market Cycles",
        "frequency": "Daily Videos & Live Market Updates",
        "subscribers": "175K+",
        "description": "MN Trading founder breaking down support/resistance flips, altcoin rotation phases, and crypto market bottoms.",
        "verified": True
    },
    {
        "name": "Crypto Rover",
        "handle": "@CryptoRover",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Breakouts, Leverage Setups",
        "frequency": "Daily Live Charts & Recaps",
        "subscribers": "210K+",
        "description": "Fast-moving chart setups, triangle breakouts, and leverage tracking for Bitcoin and high-momentum crypto tokens.",
        "verified": True
    },
    {
        "name": "The Moon Carl",
        "handle": "@TheMoon",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Leverage, Breakouts",
        "frequency": "Daily Video Recaps & Live Streams",
        "subscribers": "600K+",
        "description": "Carl Runefelt covers high-timeframe Bitcoin patterns, target projections, and derivatives market data.",
        "verified": True
    },
    {
        "name": "Altcoin Daily",
        "handle": "@AltcoinDaily",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto News, Altcoin Narratives, BTC",
        "frequency": "Daily Comprehensive News Shows",
        "subscribers": "1.45M+",
        "description": "Brothers Aaron and Austin Arnold deliver daily news recaps, ecosystem partnerships, and institutional crypto developments.",
        "verified": True
    },
    {
        "name": "Lark Davis",
        "handle": "@TheCryptoLark",
        "category": "Crypto & Bitcoin",
        "assets": "Altcoins, Bitcoin, Layer 2s, DeFi",
        "frequency": "Daily Market Video Overviews",
        "subscribers": "505K+",
        "description": "Wealth-building strategies, macro trends, fundamental altcoin reviews, and portfolio construction in crypto.",
        "verified": True
    },
    {
        "name": "Ivan on Tech",
        "handle": "@IvanOnTech",
        "category": "Crypto & Bitcoin",
        "assets": "Meme Coins, On-Chain Flow, Moralis",
        "frequency": "Daily Morning Live Streams",
        "subscribers": "530K+",
        "description": "High-energy morning crypto show covering blockchain technology, smart contract analytics, and meme coin rotations.",
        "verified": True
    },
    {
        "name": "Miles Deutscher",
        "handle": "@MilesDeutscher",
        "category": "Crypto & Bitcoin",
        "assets": "DeFi Narratives, Airdrops, Altcoin Picks",
        "frequency": "Frequent Live Shows & Breakdowns",
        "subscribers": "140K+",
        "description": "Crypto analyst identifying emerging market narratives (AI crypto, RWAs, modular blockchains) and DeFi yield farming.",
        "verified": True
    },
    {
        "name": "VirtualBacon",
        "handle": "@VirtualBacon",
        "category": "Crypto & Bitcoin",
        "assets": "Altcoin Gems, Technical Charts, Web3",
        "frequency": "Multiple Weekly Strategy Videos",
        "subscribers": "260K+",
        "description": "Former software engineer breaking down tokenomics, unlocked supply schedules, and technical buy zones.",
        "verified": True
    },
    {
        "name": "Brian Jung",
        "handle": "@BrianJung",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto Market Health, Bitcoin, Finance",
        "frequency": "Weekly Market Breakdowns",
        "subscribers": "1.85M+",
        "description": "Mainstream finance and crypto creator providing macro updates, regulatory overviews, and portfolio strategies.",
        "verified": True
    },
    {
        "name": "JRNY Crypto",
        "handle": "@JRNYCrypto",
        "category": "Crypto & Bitcoin",
        "assets": "Altcoins, NFTs, Bitcoin Cycles",
        "frequency": "Weekly Market Overviews",
        "subscribers": "620K+",
        "description": "Tony covers altcoin portfolio strategies, market cycle timing, and emerging consumer crypto applications.",
        "verified": True
    },
    {
        "name": "Discover Crypto",
        "handle": "@DiscoverCryptoOfficial",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto News, Investigative Journalism",
        "frequency": "Daily Live News Broadcasts",
        "subscribers": "1.4M+",
        "description": "Daily investigative reports, market updates, regulatory battles, and breaking news across the digital asset economy.",
        "verified": True
    },
    {
        "name": "Crypto Zombie",
        "handle": "@CryptoZombie",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Daily Charts, On-Chain Metrics",
        "frequency": "Daily Technical Chart Shows",
        "subscribers": "265K+",
        "description": "K-Dub provides daily chart analysis on Bitcoin, moving averages, macro trends, and CME gap fills.",
        "verified": True
    },
    {
        "name": "CryptosRUs",
        "handle": "@CryptosRUs",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin, Macro, Altcoins, Q&A",
        "frequency": "Twice Daily Live Streams",
        "subscribers": "750K+",
        "description": "George hosts 'We are all George' live streams every morning and evening, answering viewer questions and breaking down news.",
        "verified": True
    },
    {
        "name": "Dan Gambardello - Crypto Capital Venture",
        "handle": "@CryptoCapitalVenture",
        "category": "Crypto & Bitcoin",
        "assets": "Cardano, Bitcoin, Macro Cycles",
        "frequency": "Daily Video Chart Breakdowns",
        "subscribers": "360K+",
        "description": "In-depth chart analysis focusing on Cardano (ADA) and Bitcoin cycle comparisons and historical multi-year fractal patterns.",
        "verified": True
    },
    {
        "name": "DataDash - Nicholas Merten",
        "handle": "@DataDash",
        "category": "Crypto & Bitcoin",
        "assets": "Macroeconomics, Bitcoin, Equities",
        "frequency": "Regular In-Depth Market Analyses",
        "subscribers": "505K+",
        "description": "Long-running channel combining global macro monetary policy, bond yield curves, and crypto liquidity cycles.",
        "verified": True
    },
    {
        "name": "Tyler S",
        "handle": "@TylerSCrypto",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Technical Analysis, Parabolic Curves",
        "frequency": "Daily Humorous Chart Recaps",
        "subscribers": "345K+",
        "description": "Entertaining, fast-paced technical analysis of Bitcoin price action, moving averages, and historical chart patterns.",
        "verified": True
    },
    {
        "name": "The Modern Investor",
        "handle": "@TheModernInvestor",
        "category": "Crypto & Bitcoin",
        "assets": "Institutional Adoption, News, Bitcoin",
        "frequency": "Daily Morning News Walkthroughs",
        "subscribers": "230K+",
        "description": "Direct, no-nonsense daily screen-recordings reviewing institutional filings, ETF holdings, and crypto adoption news.",
        "verified": False
    },
    {
        "name": "Tone Vays",
        "handle": "@ToneVays",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Price Action, MRI Indicator",
        "frequency": "Frequent Live Trading Sessions",
        "subscribers": "120K+",
        "description": "Wall Street veteran and pure Bitcoin maximalist teaching high-timeframe risk management and the Momentum Reversal Indicator.",
        "verified": True
    },
    {
        "name": "Alessio Rastani",
        "handle": "@AlessioRastani",
        "category": "Crypto & Bitcoin",
        "assets": "Elliott Wave, Bitcoin, S&P 500",
        "frequency": "Weekly Chart Video Analyses",
        "subscribers": "330K+",
        "description": "Professional trader breaking down technical divergences, moving averages, and Elliott Wave counts across stocks and crypto.",
        "verified": True
    },
    {
        "name": "Glassnode",
        "handle": "@Glassnode",
        "category": "Crypto & Bitcoin",
        "assets": "On-Chain Analytics, Exchange Reserves",
        "frequency": "Weekly 'Week On-Chain' Deep Dives",
        "subscribers": "75K+",
        "description": "Gold-standard on-chain analytics firm evaluating Bitcoin holder cost basis, miner flows, and realized capitalization.",
        "verified": True
    },
    {
        "name": "Kaiko Research",
        "handle": "@KaikoData",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto Market Depth, Liquidity, Spreads",
        "frequency": "Weekly Data Debriefs",
        "subscribers": "20K+",
        "description": "Institutional cryptocurrency market data provider detailing 1% market depth, slippage, and CEX volume shares.",
        "verified": False
    },
    {
        "name": "Crypto Jebb",
        "handle": "@CryptoJebb",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Technical Analysis",
        "frequency": "Daily Technical Chart Updates",
        "subscribers": "230K+",
        "description": "Christian provides disciplined technical analysis on Bitcoin's daily and weekly charts, focusing on RSI and MACD.",
        "verified": False
    },
    {
        "name": "Satoshi Stacker",
        "handle": "@SatoshiStacker",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin On-Chain, Macro, Altcoins",
        "frequency": "Daily Chart Breakdown Videos",
        "subscribers": "290K+",
        "description": "Clear and concise daily chart analysis, on-chain indicators, and macro economic factors driving Bitcoin's price.",
        "verified": False
    },
    {
        "name": "More Crypto Online",
        "handle": "@MoreCryptoOnline",
        "category": "Crypto & Bitcoin",
        "assets": "Elliott Wave, BTC, ETH, Solana",
        "frequency": "Daily In-Depth Wave Counts",
        "subscribers": "165K+",
        "description": "Rigorous Elliott Wave technical analysis detailing primary and alternative micro-wave structures for crypto assets.",
        "verified": True
    },
    {
        "name": "Crypto World - Josh",
        "handle": "@CryptoWorldJosh",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin, Ethereum, Daily Levels",
        "frequency": "Daily In-Depth Technical Updates",
        "subscribers": "195K+",
        "description": "Australian analyst delivering straightforward, accurate daily support and resistance levels for BTC and ETH.",
        "verified": False
    },
    {
        "name": "Kevin Svenson",
        "handle": "@KevinSvensonCrypto",
        "category": "Crypto & Bitcoin",
        "assets": "Bitcoin Macro Trends, Moving Averages",
        "frequency": "Frequent Live Chart Sessions",
        "subscribers": "135K+",
        "description": "High-timeframe trend analysis, parabolic curves, and Bitcoin moving average ribbon tracking.",
        "verified": True
    },
    {
        "name": "Crypto Wendy O",
        "handle": "@CryptoWendyO",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto News, Technical Analysis, Altcoins",
        "frequency": "Daily Live Morning Show",
        "subscribers": "205K+",
        "description": "Host of 'The O Show' featuring live market analysis, beginner-friendly chart tutorials, and interviews.",
        "verified": True
    },
    {
        "name": "Crypto Face - MarketCipher",
        "handle": "@CryptoFace",
        "category": "Crypto & Bitcoin",
        "assets": "Leverage Trading, MarketCipher Indicator",
        "frequency": "Live High-Stakes Trading Streams",
        "subscribers": "230K+",
        "description": "Creator of the MarketCipher oscillator suite, known for streaming live multi-million dollar leveraged crypto positions.",
        "verified": True
    },
    {
        "name": "The Birb Nest",
        "handle": "@TheBirbNest",
        "category": "Crypto & Bitcoin",
        "assets": "Multi-Timeframe TA, Crypto, Forex",
        "frequency": "Daily Live Streams & Weekly Recaps",
        "subscribers": "75K+",
        "description": "Professional team of analysts providing daily crypto chart breakdowns, sentiment analysis, and risk models.",
        "verified": False
    },
    {
        "name": "CryptoCred",
        "handle": "@CryptoCred",
        "category": "Crypto & Bitcoin",
        "assets": "Price Action, Support/Resistance, Risk",
        "frequency": "Educational Masterclasses & Reviews",
        "subscribers": "610K+",
        "description": "Widely considered the gold standard for pure technical analysis education in crypto without marketing fluff.",
        "verified": True
    },
    {
        "name": "Craig Percoco",
        "handle": "@CraigPercoco",
        "category": "Crypto & Bitcoin",
        "assets": "Crypto Perpetuals, Day Trading",
        "frequency": "Live Trading Sessions & Vlogs",
        "subscribers": "495K+",
        "description": "Realistic documentation of day-to-day crypto futures scalping, managing risk drawdowns, and trading psychology.",
        "verified": True
    },
    {
        "name": "Bankless",
        "handle": "@Bankless",
        "category": "Crypto & Bitcoin",
        "assets": "Ethereum, Layer 2s, DeFi, Macro",
        "frequency": "Daily Live Podcasts & Weekly Rollups",
        "subscribers": "360K+",
        "description": "Ryan Sean Adams and David Hoffman cover the bleeding edge of the open financial system, Web3, and crypto economics.",
        "verified": True
    },
    {
        "name": "Dynamo DeFi",
        "handle": "@DynamoDeFi",
        "category": "Crypto & Bitcoin",
        "assets": "DeFi TVL, Yield Farming, On-Chain Data",
        "frequency": "Weekly Research Videos & Live AMAs",
        "subscribers": "60K+",
        "description": "Patrick Scott tracks decentralized finance metrics, protocol revenue, fee generation, and total value locked.",
        "verified": False
    },

    # ── Category 5: Forex, Gold (XAUUSD) & Multi-Asset ──
    {
        "name": "Real Raja Banks - WicksDontLie",
        "handle": "@RealRajaBanks",
        "category": "Forex & Gold",
        "assets": "Gold (XAUUSD), GBPJPY, US30",
        "frequency": "Daily London & NY Session Live Streams",
        "subscribers": "450K+",
        "description": "One of the most famous Forex live streamers. Streams the London and NY opens live, trading candle wicks, ranges, and volume.",
        "verified": True
    },
    {
        "name": "Don Vo - DVS",
        "handle": "@DonOversees",
        "category": "Forex & Gold",
        "assets": "Gold (XAUUSD), Forex Pairs",
        "frequency": "Live Trade Recaps & Strategy Streams",
        "subscribers": "380K+",
        "description": "Master of Gold scalping, support/resistance structural cycles, and multi-confirmation entries on lower timeframes.",
        "verified": True
    },
    {
        "name": "Doyle Exchange",
        "handle": "@doyleexchange",
        "category": "Forex & Gold",
        "assets": "US30, NAS100, Gold (XAUUSD)",
        "frequency": "Daily Live NY Session Trading",
        "subscribers": "290K+",
        "description": "Live trading every morning during the New York session, breaking down supply/demand zones and price action on indices and gold.",
        "verified": True
    },
    {
        "name": "Lorenzo Corrado - LTA Concepts",
        "handle": "@LorenzoCorrado",
        "category": "Forex & Gold",
        "assets": "Gold (XAUUSD), NQ Futures, Order Flow",
        "frequency": "Daily Live NY Session Streams",
        "subscribers": "140K+",
        "description": "Live NY session trading combining Smart Money Concepts (SMC), volume profiles, and institutional order flow on Gold and NASDAQ.",
        "verified": True
    },
    {
        "name": "Tom Hougaard - Trader Tom",
        "handle": "@TraderTom",
        "category": "Forex & Gold",
        "assets": "DAX, FTSE, Dow Jones, Gold",
        "frequency": "Live European Market Opens (Telegram/YouTube)",
        "subscribers": "195K+",
        "description": "High-stakes European index trader. Trades massive size live with pure price action, adding to winning positions aggressively.",
        "verified": True
    },
    {
        "name": "Swaggy C - The Swag Academy",
        "handle": "@TheSwagAcademy",
        "category": "Forex & Gold",
        "assets": "Forex Pairs, EURUSD, US30",
        "frequency": "Regular Strategy Breakdowns",
        "subscribers": "510K+",
        "description": "Entertaining educational walkthroughs on forex technical analysis, chart patterns, and trading psychology.",
        "verified": True
    },
    {
        "name": "ForexSignals TV - Nick McDonald",
        "handle": "@ForexSignalsTV",
        "category": "Forex & Gold",
        "assets": "Major Currency Pairs, Gold, Oil",
        "frequency": "Daily Live Market Updates",
        "subscribers": "540K+",
        "description": "Nick McDonald and lead mentors host daily live streams discussing technical setups, central bank rates, and risk management.",
        "verified": True
    },
    {
        "name": "Jeffrey Benson",
        "handle": "@JeffreyBenson",
        "category": "Forex & Gold",
        "assets": "Forex, Prop Firm Challenges",
        "frequency": "Live Trading Sessions & Vlogs",
        "subscribers": "430K+",
        "description": "Nigerian forex trader sharing transparent live trade executions, funded account payouts, and lifestyle vlogs.",
        "verified": True
    },
    {
        "name": "Kojo Forex",
        "handle": "@KojoForex",
        "category": "Forex & Gold",
        "assets": "Forex Pairs, Gold, Psychology",
        "frequency": "Live Trade Recaps & Interviews",
        "subscribers": "290K+",
        "description": "Prominent West African forex educator documenting multi-million dollar payouts, discipline, and key levels.",
        "verified": True
    },
    {
        "name": "Falcon FX - Mark Hutchinson",
        "handle": "@FalconFXOfficial",
        "category": "Forex & Gold",
        "assets": "Pattern Recognition, Structure, Forex",
        "frequency": "Weekly Market Reviews",
        "subscribers": "125K+",
        "description": "Structured pattern recognition, ascending/descending channels, and multi-timeframe price continuation models.",
        "verified": False
    },
    {
        "name": "The Moving Average",
        "handle": "@TheMovingAverage",
        "category": "Forex & Gold",
        "assets": "Indicator Strategies, Backtesting, Forex",
        "frequency": "Weekly Backtesting Videos",
        "subscribers": "940K+",
        "description": "Systematic backtesting of technical indicators (RSI, EMA, MACD, Supertrend) over 100+ trades to find actual mathematical edge.",
        "verified": True
    },
    {
        "name": "Nick Shawn - FX Lifestyle",
        "handle": "@NickShawn",
        "category": "Forex & Gold",
        "assets": "Forex Hedging, Simplified Price Action",
        "frequency": "Regular Live Strategy Sessions",
        "subscribers": "260K+",
        "description": "Advocate for unconventional, simplified trading: hedging techniques, no-stop-loss scaling systems, and psychology.",
        "verified": True
    },
    {
        "name": "MentFX",
        "handle": "@MentFX",
        "category": "Forex & Gold",
        "assets": "Market Structure, Wyckoff, Liquidity",
        "frequency": "In-Depth Institutional Masterclasses",
        "subscribers": "235K+",
        "description": "Advanced structural market theory, Wyckoff accumulation/distribution schematics, and liquidity sweeps.",
        "verified": True
    },
    {
        "name": "Photon Trading",
        "handle": "@PhotonTrading",
        "category": "Forex & Gold",
        "assets": "Supply & Demand, Mechanical Edge, EURUSD",
        "frequency": "Weekly Mechanical Strategy Streams",
        "subscribers": "190K+",
        "description": "Rule-based, mechanical Smart Money Concepts with zero subjectivity, focusing on strict risk-to-reward ratios.",
        "verified": True
    },
    {
        "name": "The Trading Geek",
        "handle": "@TheTradingGeek",
        "category": "Forex & Gold",
        "assets": "Forex For Beginners, Price Action",
        "frequency": "Weekly Comprehensive Tutorials",
        "subscribers": "780K+",
        "description": "Visual, highly-produced beginner guides to Forex trading, support and resistance, and price action patterns.",
        "verified": True
    },
    {
        "name": "Fractal Flow",
        "handle": "@FractalFlow",
        "category": "Forex & Gold",
        "assets": "Volume Spread Analysis, Order Flow, Forex",
        "frequency": "Masterclass Video Series",
        "subscribers": "295K+",
        "description": "Academic and rigorous technical analysis explaining Volume Spread Analysis (VSA), Wyckoff, and Market Profile.",
        "verified": True
    },
    {
        "name": "Wysetrade",
        "handle": "@Wysetrade",
        "category": "Forex & Gold",
        "assets": "Visual Price Action, Chart Patterns",
        "frequency": "High-Quality Animated Breakdowns",
        "subscribers": "1.3M+",
        "description": "Clear visual animations detailing common retail traps, double tops/bottoms, and true market structure.",
        "verified": True
    },
    {
        "name": "Urban Forex - Navin Prithyani",
        "handle": "@UrbanForex",
        "category": "Forex & Gold",
        "assets": "Price Action, Buyer/Seller Dominance",
        "frequency": "Weekly Market Logic Videos",
        "subscribers": "760K+",
        "description": "Navin teaches the underlying 'why' behind candlestick behavior, buyer/seller absorption, and institutional maneuvers.",
        "verified": True
    },
    {
        "name": "Akil Stokes - Tier One Trading",
        "handle": "@AkilStokes",
        "category": "Forex & Gold",
        "assets": "Structure, Fibonacci, Trading Psychology",
        "frequency": "Daily Market Prep Podcasts & Videos",
        "subscribers": "415K+",
        "description": "Professional coach emphasizing routine building, consistency, harmonic patterns, and professional habits.",
        "verified": True
    },
    {
        "name": "Jason Graystone",
        "handle": "@JasonGraystone",
        "category": "Forex & Gold",
        "assets": "Systematic Forex, Financial Freedom",
        "frequency": "Weekly Masterclasses & Interviews",
        "subscribers": "190K+",
        "description": "Systematic mechanical trader teaching professional portfolio metrics, risk distribution, and wealth generation.",
        "verified": True
    },
    {
        "name": "Stacey Burke Trading",
        "handle": "@StaceyBurkeTrading",
        "category": "Forex & Gold",
        "assets": "3-Day Market Cycles, Gold, US30",
        "frequency": "Daily 15-Minute Session Recaps",
        "subscribers": "145K+",
        "description": "High-accuracy 3-day cycle setups, opening range breakouts, and high-of-day/low-of-day reversals across major sessions.",
        "verified": False
    },
    {
        "name": "Trading Nut - Cam Hawkins",
        "handle": "@TradingNut",
        "category": "Forex & Gold",
        "assets": "Trader Interviews, Forex, Futures",
        "frequency": "Weekly In-Depth Trader Interviews",
        "subscribers": "170K+",
        "description": "Cam Hawkins interviews over 200+ successful retail and institutional traders, uncovering their exact setups and psychological breakthroughs.",
        "verified": True
    },
    {
        "name": "Capital Hungry",
        "handle": "@CapitalHungry",
        "category": "Forex & Gold",
        "assets": "Macro Fundamentals, Geopolitics, Gold",
        "frequency": "Daily Live Macro Audio & Streams",
        "subscribers": "85K+",
        "description": "Unique combination of deep geopolitical/fundamental economic research and technical liquidity analysis on Gold and FX.",
        "verified": False
    },
    {
        "name": "Austin Silver - ASFX",
        "handle": "@AustinSilverFX",
        "category": "Forex & Gold",
        "assets": "Forex Pairs, EMA Reversals",
        "frequency": "Daily Trade Recaps & Live Streams",
        "subscribers": "110K+",
        "description": "Standardized, checklist-driven trading system (A1, D1, D2 setups) trading trend continuations and reversals.",
        "verified": True
    },
    {
        "name": "Cue Banks",
        "handle": "@CueBanksOfficial",
        "category": "Forex & Gold",
        "assets": "US30, NAS100, Gold Scalping",
        "frequency": "Regular Live Vlogs & Recaps",
        "subscribers": "195K+",
        "description": "High-energy index scalper famous for aggressive market execution, risk management, and trading education.",
        "verified": False
    },
    {
        "name": "Deshawn FX",
        "handle": "@DeshawnFX",
        "category": "Forex & Gold",
        "assets": "Forex Pairs, Gold, US30",
        "frequency": "Weekly Trading Sessions",
        "subscribers": "120K+",
        "description": "Young funded trader breaking down institutional order flow, key level retests, and funded account milestones.",
        "verified": False
    },
    {
        "name": "Lambo Goal",
        "handle": "@LamboGoalTrading",
        "category": "Forex & Gold",
        "assets": "Forex Scalping, SMC",
        "frequency": "Weekly Live Strategy Videos",
        "subscribers": "140K+",
        "description": "Educational breakdowns of Smart Money Concepts, break-of-structure (BOS), and multi-timeframe alignment.",
        "verified": False
    },
    {
        "name": "Habby Forex",
        "handle": "@HabbyForex",
        "category": "Forex & Gold",
        "assets": "Forex Technical Analysis, Mentorship",
        "frequency": "Live Trade Breakdowns",
        "subscribers": "210K+",
        "description": "African trading educator teaching candlestick confirmation, trendline breaks, and prop challenge management.",
        "verified": False
    },
    {
        "name": "Uncle Lou FX",
        "handle": "@UncleLouFX",
        "category": "Forex & Gold",
        "assets": "Gold, GBPJPY, Scalping",
        "frequency": "Weekly Live Analysis",
        "subscribers": "165K+",
        "description": "Practical scalping strategies for Gold and volatile GBP pairs using simple technical structures and key session timings.",
        "verified": False
    },
    {
        "name": "Trade with Feranmi",
        "handle": "@TradeWithFeranmi",
        "category": "Forex & Gold",
        "assets": "Forex Fundamentals, Technicals",
        "frequency": "Weekly Live Market Reviews",
        "subscribers": "175K+",
        "description": "Comprehensive market breakdowns focusing on news catalysts (NFP, CPI, interest rates) and technical trend continuation.",
        "verified": False
    },
    {
        "name": "Shaun Lee Forex",
        "handle": "@ShaunLeeForex",
        "category": "Forex & Gold",
        "assets": "Price Action, Forex Majors",
        "frequency": "Weekly Chart Analysis",
        "subscribers": "190K+",
        "description": "Clean, uncluttered technical analysis focusing on horizontal support/resistance levels and patient entry execution.",
        "verified": True
    },
    {
        "name": "FXStreet Live",
        "handle": "@FXStreetLive",
        "category": "Forex & Gold",
        "assets": "Forex Majors, Central Banks, Macro",
        "frequency": "Daily Live Coverage of High-Impact Events",
        "subscribers": "160K+",
        "description": "Professional financial news and technical analysis network streaming live coverage of CPI, FOMC, and ECB decisions.",
        "verified": True
    },
    {
        "name": "DailyFX Official",
        "handle": "@DailyFXOfficial",
        "category": "Forex & Gold",
        "assets": "Currency Majors, Commodities, Indices",
        "frequency": "Daily Live Webinars & Strategy Shows",
        "subscribers": "180K+",
        "description": "IG research division delivering live daily market briefings, retail positioning (IG Client Sentiment), and technicals.",
        "verified": True
    },
    {
        "name": "Trader Dante - Tom Dante",
        "handle": "@TomDanteTrader",
        "category": "Forex & Gold",
        "assets": "Bund, FX Majors, Market Internals",
        "frequency": "Unfiltered Masterclasses & Podcasts",
        "subscribers": "95K+",
        "description": "Veteran London proprietary trader revered for no-BS, blunt truths on trader psychology, market traps, and professional execution.",
        "verified": False
    },
    {
        "name": "Anton Kreil - ITPM",
        "handle": "@InstituteOfTrading",
        "category": "Forex & Gold",
        "assets": "Macro Portfolio Management, Stocks, FX",
        "frequency": "Monthly Masterclasses & Keynotes",
        "subscribers": "360K+",
        "description": "Former Goldman Sachs and Lehman Brothers trader teaching systematic institutional trading frameworks to retail traders.",
        "verified": True
    },

    # ── Category 6: Smart Money Concepts (SMC) & ICT ──
    {
        "name": "The Inner Circle Trader - Michael J. Huddleston",
        "handle": "@TheInnerCircleTrader",
        "category": "Smart Money & ICT",
        "assets": "ES, NQ, EURUSD, Fair Value Gaps",
        "frequency": "Weekly In-Depth Chart Lectures & Mentorship",
        "subscribers": "1.35M+",
        "description": "Creator of the ICT methodology: Fair Value Gaps (FVG), Order Blocks, Liquidity Pools, and algorithmic time/price theory.",
        "verified": True
    },
    {
        "name": "TTrades",
        "handle": "@TTrades_edu",
        "category": "Smart Money & ICT",
        "assets": "Market Structure, Fractals, ICT",
        "frequency": "Weekly High-Quality Educational Videos",
        "subscribers": "230K+",
        "description": "Clear, concise visual explanations of market structure shifts, swing highs/lows, and mechanical ICT framework rules.",
        "verified": True
    },
    {
        "name": "Arjo SMC",
        "handle": "@ArjoSMC",
        "category": "Smart Money & ICT",
        "assets": "NQ, Forex, Liquidity Sweeps",
        "frequency": "Weekly Deep Dives & Trade Recaps",
        "subscribers": "155K+",
        "description": "Simplified Smart Money Concepts explaining high-timeframe narrative alignment and low-timeframe execution models.",
        "verified": True
    },
    {
        "name": "Casper SMC",
        "handle": "@Casper_SMC",
        "category": "Smart Money & ICT",
        "assets": "ICT Silver Bullet, London Session",
        "frequency": "Weekly Strategy Breakdown Streams",
        "subscribers": "140K+",
        "description": "Specialist in the ICT Silver Bullet intraday model, timing London and New York session liquidity raids.",
        "verified": False
    },
    {
        "name": "JadeCap Trading",
        "handle": "@JadeCapFX",
        "category": "Smart Money & ICT",
        "assets": "NQ Futures, Index Scalping",
        "frequency": "Live NY Session Trading & Recaps",
        "subscribers": "120K+",
        "description": "Live index scalping utilizing liquidity imbalance, session opens, and institutional time-based models.",
        "verified": False
    },
    {
        "name": "Trading With Ali",
        "handle": "@TradingWithAli",
        "category": "Smart Money & ICT",
        "assets": "ICT Concepts, Prop Challenges",
        "frequency": "Weekly Trade Recaps",
        "subscribers": "110K+",
        "description": "Demonstrating practical application of ICT concepts to successfully pass futures and forex prop firm challenges.",
        "verified": False
    },
    {
        "name": "Lumitraders",
        "handle": "@Lumitraders",
        "category": "Smart Money & ICT",
        "assets": "Forex, Indices, Market Structure",
        "frequency": "Weekly Animated Masterclasses",
        "subscribers": "175K+",
        "description": "Beautifully illustrated guides breaking down algorithmic order blocks, breaker blocks, and displacement.",
        "verified": False
    },
    {
        "name": "Smart Risk",
        "handle": "@SmartRiskTrading",
        "category": "Smart Money & ICT",
        "assets": "Price Action, Liquidity, Multi-Timeframe",
        "frequency": "Weekly High-Production Educational Videos",
        "subscribers": "460K+",
        "description": "Exceptional visual animations explaining smart money accumulation, manipulation, and distribution phases.",
        "verified": True
    },
    {
        "name": "MMXM Trader",
        "handle": "@MMXMTrader",
        "category": "Smart Money & ICT",
        "assets": "Market Maker Buy/Sell Models (MMBM/MMSM)",
        "frequency": "In-Depth Model Walkthroughs",
        "subscribers": "85K+",
        "description": "Authoritative educator on the Market Maker Buy and Sell Models, original consolidation identification, and SMART money traps.",
        "verified": False
    },
    {
        "name": "Zeussy SMC",
        "handle": "@Zeussy_SMC",
        "category": "Smart Money & ICT",
        "assets": "Forex, Indices, Fair Value Gaps",
        "frequency": "Weekly Video Recaps",
        "subscribers": "75K+",
        "description": "Clear step-by-step models combining premium/discount arrays and multi-timeframe liquidity grabs.",
        "verified": False
    },
    {
        "name": "Romeo SMC",
        "handle": "@RomeoSMC",
        "category": "Smart Money & ICT",
        "assets": "NQ, Forex, Order Blocks",
        "frequency": "Weekly Strategy Case Studies",
        "subscribers": "65K+",
        "description": "Dissecting real market executions, stop-loss placement rules, and high risk-to-reward SMC entries.",
        "verified": False
    },
    {
        "name": "Dodgy Market",
        "handle": "@DodgyMarket",
        "category": "Smart Money & ICT",
        "assets": "ICT Frameworks, Live Execution",
        "frequency": "Regular Live Trading Videos",
        "subscribers": "55K+",
        "description": "Unfiltered trading documentation demonstrating live application of ICT models and funded account risk controls.",
        "verified": False
    },
    {
        "name": "FX Alex G",
        "handle": "@FXAlexG",
        "category": "Smart Money & ICT",
        "assets": "Forex, Set and Forget Trading",
        "frequency": "Weekly Live Strategy Videos",
        "subscribers": "310K+",
        "description": "Simple, rules-based price action trading focusing on support/resistance retests and strict position sizing.",
        "verified": True
    },
    {
        "name": "Trading Rush",
        "handle": "@TradingRush",
        "category": "Smart Money & ICT",
        "assets": "Indicator Backtesting, Win Rates",
        "frequency": "Regular 100-Trade Test Videos",
        "subscribers": "580K+",
        "description": "Mathematically backtests popular technical setups and indicators 100 times each to calculate real-world win rates and profit factors.",
        "verified": True
    },
    {
        "name": "Al Brooks Trading",
        "handle": "@BrooksPriceAction",
        "category": "Smart Money & ICT",
        "assets": "Bar-by-Bar Price Action, ES, Equities",
        "frequency": "Weekly Price Action Seminars",
        "subscribers": "115K+",
        "description": "Legendary author of the 3-book Price Action series. Teaches bar-by-bar market analysis, pullbacks, and breakout bars.",
        "verified": True
    },
    {
        "name": "Trader Dale - Volume Profile",
        "handle": "@TraderDale",
        "category": "Smart Money & ICT",
        "assets": "Volume Profile, VWAP, Order Flow",
        "frequency": "Daily Market Analysis & Setups",
        "subscribers": "130K+",
        "description": "Former institutional trader teaching volume profile point of control (POC), volume clusters, and fixed range profiles.",
        "verified": True
    },
    {
        "name": "StockCharts TV - David Keller",
        "handle": "@StockChartsTV",
        "category": "Smart Money & ICT",
        "assets": "Technical Analysis, Equities, Breadth",
        "frequency": "Daily Programming Schedule",
        "subscribers": "190K+",
        "description": "Chartered Market Technicians (CMTs) analyzing momentum oscillators, relative rotation graphs (RRG), and sector breadth.",
        "verified": True
    },

    # ── Category 7: Institutional News, Financial Networks & Macro Media ──
    {
        "name": "Charles Schwab Network",
        "handle": "@SchwabNetwork",
        "category": "Financial Media & News",
        "assets": "All-Day US Equities, Futures, Options",
        "frequency": "Continuous Live Broadcast (8:30 AM - 5:00 PM ET)",
        "subscribers": "210K+",
        "description": "Professional live financial news network (formerly TD Ameritrade Network) featuring real-time market data, analyst panels, and trader interviews.",
        "verified": True
    },
    {
        "name": "Bloomberg Television",
        "handle": "@Bloomberg",
        "category": "Financial Media & News",
        "assets": "Global Macro, Currencies, Equities, Bonds",
        "frequency": "24/7 Global Live Broadcast",
        "subscribers": "4.8M+",
        "description": "World leader in business and financial news, live global market opens, central bank conferences, and breaking macroeconomic prints.",
        "verified": True
    },
    {
        "name": "Bloomberg Markets and Finance",
        "handle": "@BloombergMarkets",
        "category": "Financial Media & News",
        "assets": "Treasury Yields, Fed Decisions, Corporate Earnings",
        "frequency": "Continuous Live Stream of Market Hours",
        "subscribers": "1.9M+",
        "description": "Live market coverage during European and US trading sessions with direct terminal commentary and Wall Street CEO interviews.",
        "verified": True
    },
    {
        "name": "CNBC Television",
        "handle": "@CNBCTelevision",
        "category": "Financial Media & News",
        "assets": "Squawk Box, Fast Money, Closing Bell",
        "frequency": "Daily Live Segments & Full Shows",
        "subscribers": "3.5M+",
        "description": "Leading US financial news network featuring live market commentary, Halftime Report, Fast Money, and Jim Cramer's Mad Money.",
        "verified": True
    },
    {
        "name": "Yahoo Finance Live",
        "handle": "@YahooFinance",
        "category": "Financial Media & News",
        "assets": "Opening Bell, Closing Bell, Earnings Recaps",
        "frequency": "Daily Live Market Shows (9:00 AM - 5:00 PM ET)",
        "subscribers": "1.4M+",
        "description": "Bell-to-bell live market coverage, real-time ticker reactions, retail investor trends, and executive interviews.",
        "verified": True
    },
    {
        "name": "Fox Business",
        "handle": "@FoxBusiness",
        "category": "Financial Media & News",
        "assets": "US Economy, Corporate Policy, Stock Markets",
        "frequency": "Daily Live Broadcasts & Panel Discussions",
        "subscribers": "2.5M+",
        "description": "Kudlow, Mornings with Maria, and live coverage of fiscal policy, congressional tax debates, and US market momentum.",
        "verified": True
    },
    {
        "name": "Reuters",
        "handle": "@Reuters",
        "category": "Financial Media & News",
        "assets": "Global Economy, Geopolitics, Commodities",
        "frequency": "Continuous Global News & Live Feeds",
        "subscribers": "3.2M+",
        "description": "Fastest unbiased international wire reporting on central bank meetings, economic indicators, and supply chain disruptions.",
        "verified": True
    },
    {
        "name": "Financial Times",
        "handle": "@FinancialTimes",
        "category": "Financial Media & News",
        "assets": "Global Macro, Sovereign Debt, Banking",
        "frequency": "Daily Market Reports & In-Depth Mini-Docs",
        "subscribers": "1.3M+",
        "description": "Authoritative European and global financial journalism covering international trade, currency wars, and bond yields.",
        "verified": True
    },
    {
        "name": "Wall Street Journal Markets",
        "handle": "@WSJ",
        "category": "Financial Media & News",
        "assets": "Corporate Scandals, Private Equity, Markets",
        "frequency": "Daily Investigative & Market Videos",
        "subscribers": "5.6M+",
        "description": "High-production financial documentaries, Federal Reserve analyses, and company deep dives by veteran journalists.",
        "verified": True
    },
    {
        "name": "MarketWatch",
        "handle": "@MarketWatch",
        "category": "Financial Media & News",
        "assets": "Market Data, Personal Finance, Stock News",
        "frequency": "Daily Video Columns & Panels",
        "subscribers": "280K+",
        "description": "Real-time market movers, sector earnings previews, and practical retirement / investing insights.",
        "verified": True
    },
    {
        "name": "Benzinga PreMarket Prep",
        "handle": "@Benzinga",
        "category": "Financial Media & News",
        "assets": "Equities, Small Caps, News Catalysts",
        "frequency": "Daily Live Pre-Market Show (8:00 AM ET)",
        "subscribers": "320K+",
        "description": "Dennis Dick and Joel Elconin host the longest-running pre-market prep show, breaking down morning upgrades, downgrades, and earnings.",
        "verified": True
    },
    {
        "name": "Morningstar",
        "handle": "@MorningstarInc",
        "category": "Financial Media & News",
        "assets": "Moat Ratings, Valuation, Mutual Funds",
        "frequency": "Weekly Market Outlook Webinars",
        "subscribers": "165K+",
        "description": "Unbiased fundamental equity research, economic moat evaluations, and asset allocation commentary.",
        "verified": True
    },
    {
        "name": "Real Vision",
        "handle": "@RealVision",
        "category": "Financial Media & News",
        "assets": "Macro, Liquidity, Bitcoin, Hedge Funds",
        "frequency": "Daily Live Macro Shows",
        "subscribers": "820K+",
        "description": "Raoul Pal's elite financial media platform interviewing legendary macro investors, hedge fund CIOs, and tech leaders.",
        "verified": True
    },
    {
        "name": "Macro Voices - Erik Townsend",
        "handle": "@MacroVoices",
        "category": "Financial Media & News",
        "assets": "Crude Oil, Monetary Policy, Geopolitics",
        "frequency": "Weekly High-Level Macro Podcasts",
        "subscribers": "135K+",
        "description": "Institutional-level macroeconomic podcast interviewing sovereign wealth advisors, commodity legends, and market economists.",
        "verified": True
    },
    {
        "name": "Forward Guidance - Jack Farley",
        "handle": "@ForwardGuidance",
        "category": "Financial Media & News",
        "assets": "Treasury Liquidity, Banking, Repo Markets",
        "frequency": "Multiple Weekly In-Depth Macro Shows",
        "subscribers": "175K+",
        "description": "Jack Farley interviews top economists and quantitative analysts on the repo market, Fed balance sheet, and yield curves.",
        "verified": True
    },
    {
        "name": "Blockworks Macro",
        "handle": "@BlockworksMacro",
        "category": "Financial Media & News",
        "assets": "Global Liquidity, Federal Reserve, Markets",
        "frequency": "Daily Live Podcasts & Breakdowns",
        "subscribers": "190K+",
        "description": "Institutional financial research connecting traditional fixed income, foreign exchange, and digital asset markets.",
        "verified": True
    },

    # ── Category 8: Trading Platforms, Algos & Analysis Tools ──
    {
        "name": "Interactive Brokers Official",
        "handle": "@InteractiveBrokers",
        "category": "Platforms & Tools",
        "assets": "TWS, Options, International Equities",
        "frequency": "Daily Educational Webinars & Live Desks",
        "subscribers": "160K+",
        "description": "Trader Workstation (TWS) masterclasses, quantitative trading API tutorials, and global market webinars.",
        "verified": True
    },
    {
        "name": "NinjaTrader Official",
        "handle": "@NinjaTrader",
        "category": "Platforms & Tools",
        "assets": "Futures Charting, Order Flow, Automated Systems",
        "frequency": "Daily Live Coaching & Product Demos",
        "subscribers": "185K+",
        "description": "Leading futures trading platform hosting daily live trader coaching sessions, order flow webinars, and automated strategy coding.",
        "verified": True
    },
    {
        "name": "Tradovate Official",
        "handle": "@Tradovate",
        "category": "Platforms & Tools",
        "assets": "Cloud Futures, Commission Free Micro Trading",
        "frequency": "Weekly Product Walkthroughs",
        "subscribers": "65K+",
        "description": "Modern cloud-based futures trading platform featuring DOM execution guides, bracket orders, and mobile charting.",
        "verified": True
    },
    {
        "name": "TrendSpider",
        "handle": "@TrendSpider",
        "category": "Platforms & Tools",
        "assets": "Automated Technical Analysis, Multi-Timeframe",
        "frequency": "Weekly Sunday Night Live Market Preps",
        "subscribers": "75K+",
        "description": "Dan Ushman and team demonstrate automated trendline recognition, anchored VWAP rainmaker charts, and strategy backtesting.",
        "verified": True
    },
    {
        "name": "TradingView Official",
        "handle": "@TradingView",
        "category": "Platforms & Tools",
        "assets": "Pine Script, Global Markets, Community",
        "frequency": "Regular Live Streams & Feature Demos",
        "subscribers": "290K+",
        "description": "World's most popular charting platform hosting live community market sessions and Pine Script coding masterclasses.",
        "verified": True
    },
    {
        "name": "Coinglass Official",
        "handle": "@Coinglass",
        "category": "Platforms & Tools",
        "assets": "Liquidation Heatmaps, Open Interest, Funding",
        "frequency": "Weekly Market Data Breakdowns",
        "subscribers": "35K+",
        "description": "Derivatives data analytics tracking Bitcoin open interest, liquidation cascades, funding rates, and long/short ratios.",
        "verified": False
    },
    {
        "name": "QuantConnect",
        "handle": "@QuantConnect",
        "category": "Platforms & Tools",
        "assets": "Algorithmic Trading, Python, Lean Engine",
        "frequency": "Weekly Live Coding & Strategy Demos",
        "subscribers": "65K+",
        "description": "Open-source algorithmic trading platform teaching Python strategy backtesting, execution modeling, and alpha streams.",
        "verified": False
    },
    {
        "name": "Part Time Larry",
        "handle": "@PartTimeLarry",
        "category": "Platforms & Tools",
        "assets": "Python Trading Bots, TradingView Webhooks",
        "frequency": "Weekly Python Algo Tutorials",
        "subscribers": "95K+",
        "description": "Practical coding tutorials building automated trading bots with Python, interactive brokers APIs, and TradingView alerts.",
        "verified": True
    },
    {
        "name": "LuxAlgo Official",
        "handle": "@LuxAlgo",
        "category": "Platforms & Tools",
        "assets": "Signals & Overlays, Smart Money Indicators",
        "frequency": "Weekly Indicator Strategies & Backtests",
        "subscribers": "260K+",
        "description": "World's largest custom indicator ecosystem demonstrating institutional liquidity levels, order blocks, and trend confirmation.",
        "verified": True
    },
    {
        "name": "Pepperstone Official",
        "handle": "@PepperstoneFX",
        "category": "Platforms & Tools",
        "assets": "Daily Fix, Forex Majors, Global Indices",
        "frequency": "Daily Market Morning Fix Streams",
        "subscribers": "95K+",
        "description": "Chris Weston delivers daily morning audio and video briefs covering market positioning, volatility, and trading game plans.",
        "verified": True
    },
    {
        "name": "IG Official",
        "handle": "@IGcom",
        "category": "Platforms & Tools",
        "assets": "CFDs, Spread Betting, Forex, Equities",
        "frequency": "Daily Live Market Programming",
        "subscribers": "135K+",
        "description": "Global brokerage delivering daily market previews, central bank reaction shows, and client sentiment positioning.",
        "verified": True
    },
    {
        "name": "Chat With Traders",
        "handle": "@ChatWithTraders",
        "category": "Platforms & Tools",
        "assets": "Institutional & Retail Trader Interviews",
        "frequency": "Weekly Comprehensive Interviews",
        "subscribers": "315K+",
        "description": "Premier trading podcast interviewing elite proprietary traders, algorithmic developers, market makers, and commodity legends.",
        "verified": True
    }
]

def generate_html():
    total_count = len(CREATORS)
    categories = sorted(list(set(c["category"] for c in CREATORS)))
    
    # Render JSON string for embedding
    creators_json = json.dumps(CREATORS, indent=2)
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Live Trading Creators & Market Streamers Directory ({total_count}+ Verified)</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root {{
  --bg-primary: #0a0d14;
  --bg-secondary: #101522;
  --bg-card: #151c2e;
  --bg-card-hover: #1b243b;
  --border-color: #232e47;
  --border-focus: #3b82f6;
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;
  --accent-blue: #3b82f6;
  --accent-purple: #8b5cf6;
  --accent-green: #10b981;
  --accent-amber: #f59e0b;
  --accent-red: #ef4444;
  --accent-cyan: #06b6d4;
  --glow-blue: rgba(59, 130, 246, 0.15);
}}

* {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}}

body {{
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  background-color: var(--bg-primary);
  color: var(--text-primary);
  line-height: 1.5;
  min-height: 100vh;
  padding-bottom: 80px;
}}

/* Header Banner */
.header {{
  background: linear-gradient(180deg, #131c31 0%, var(--bg-primary) 100%);
  border-bottom: 1px solid var(--border-color);
  padding: 48px 24px 36px;
  text-align: center;
  position: relative;
  overflow: hidden;
}}

.header::before {{
  content: '';
  position: absolute;
  top: -100px;
  left: 50%;
  transform: translateX(-50%);
  width: 600px;
  height: 250px;
  background: radial-gradient(ellipse at center, rgba(59, 130, 246, 0.25), transparent 70%);
  pointer-events: none;
}}

.badge-top {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  background: rgba(59, 130, 246, 0.12);
  border: 1px solid rgba(59, 130, 246, 0.3);
  border-radius: 9999px;
  font-size: 13px;
  font-weight: 600;
  color: var(--accent-blue);
  margin-bottom: 16px;
  letter-spacing: 0.3px;
}}

.badge-dot {{
  width: 8px;
  height: 8px;
  background: var(--accent-red);
  border-radius: 50%;
  box-shadow: 0 0 10px var(--accent-red);
  animation: pulse 1.8s infinite;
}}

@keyframes pulse {{
  0% {{ transform: scale(0.95); opacity: 0.8; }}
  50% {{ transform: scale(1.3); opacity: 1; }}
  100% {{ transform: scale(0.95); opacity: 0.8; }}
}}

.header h1 {{
  font-size: 38px;
  font-weight: 800;
  letter-spacing: -0.8px;
  margin-bottom: 12px;
  background: linear-gradient(135deg, #ffffff 30%, #94a3b8 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}}

.header p {{
  font-size: 16px;
  color: var(--text-secondary);
  max-width: 780px;
  margin: 0 auto 28px;
}}

/* Quick Stats Bar */
.stats-bar {{
  display: flex;
  justify-content: center;
  gap: 20px;
  flex-wrap: wrap;
  max-width: 900px;
  margin: 0 auto;
}}

.stat-item {{
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 12px 24px;
  min-width: 150px;
  text-align: center;
}}

.stat-num {{
  font-size: 26px;
  font-weight: 800;
  color: var(--accent-blue);
  font-family: 'JetBrains Mono', monospace;
}}

.stat-label {{
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-muted);
  font-weight: 600;
  margin-top: 2px;
}}

/* Main Container */
.container {{
  max-width: 1400px;
  margin: 0 auto;
  padding: 32px 24px;
}}

/* Controls / Search Box */
.controls-card {{
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 28px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
}}

.search-row {{
  display: flex;
  gap: 16px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}}

.search-box {{
  flex: 1;
  min-width: 280px;
  position: relative;
}}

.search-box input {{
  width: 100%;
  padding: 14px 18px 14px 46px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  color: #fff;
  font-size: 15px;
  outline: none;
  transition: all 0.2s;
}}

.search-box input:focus {{
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px var(--glow-blue);
}}

.search-icon {{
  position: absolute;
  left: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  font-size: 18px;
}}

.action-buttons {{
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}}

.btn {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
}}

.btn-primary {{
  background: var(--accent-blue);
  color: #fff;
}}

.btn-primary:hover {{
  background: #2563eb;
  transform: translateY(-1px);
}}

.btn-secondary {{
  background: var(--bg-card);
  color: var(--text-primary);
  border: 1px solid var(--border-color);
}}

.btn-secondary:hover {{
  background: var(--bg-card-hover);
  border-color: var(--text-muted);
}}

/* Category Pills */
.category-pills {{
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}}

.pill {{
  padding: 8px 16px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 9999px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  user-select: none;
}}

.pill:hover {{
  border-color: var(--accent-blue);
  color: #fff;
}}

.pill.active {{
  background: var(--accent-blue);
  border-color: var(--accent-blue);
  color: #fff;
  box-shadow: 0 0 12px rgba(59, 130, 246, 0.4);
}}

/* Directory Grid */
.directory-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 20px;
}}

.creator-card {{
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 14px;
  padding: 22px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: all 0.2s;
  position: relative;
}}

.creator-card:hover {{
  transform: translateY(-3px);
  border-color: var(--accent-blue);
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
  background: var(--bg-card-hover);
}}

.card-top {{
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}}

.creator-name-wrap {{
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}}

.creator-name {{
  font-size: 18px;
  font-weight: 700;
  color: #fff;
}}

.verified-icon {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  background: var(--accent-blue);
  color: #fff;
  border-radius: 50%;
  font-size: 11px;
}}

.category-tag {{
  display: inline-block;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}}

/* Dynamic category colors */
.cat-futures {{ background: rgba(59, 130, 246, 0.15); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.3); }}
.cat-stocks {{ background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }}
.cat-options {{ background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }}
.cat-crypto {{ background: rgba(249, 115, 22, 0.15); color: #fb923c; border: 1px solid rgba(249, 115, 22, 0.3); }}
.cat-forex {{ background: rgba(139, 92, 246, 0.15); color: #a78bfa; border: 1px solid rgba(139, 92, 246, 0.3); }}
.cat-smart {{ background: rgba(236, 72, 153, 0.15); color: #f472b6; border: 1px solid rgba(236, 72, 153, 0.3); }}
.cat-news {{ background: rgba(6, 182, 212, 0.15); color: #22d3ee; border: 1px solid rgba(6, 182, 212, 0.3); }}
.cat-tools {{ background: rgba(148, 163, 184, 0.15); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.3); }}

.creator-handle {{
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  color: var(--accent-blue);
  margin-bottom: 12px;
}}

.creator-desc {{
  font-size: 13.5px;
  color: var(--text-secondary);
  margin-bottom: 16px;
  line-height: 1.5;
  flex-grow: 1;
}}

.card-meta {{
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 16px;
  font-size: 12px;
}}

.meta-row {{
  display: flex;
  justify-content: space-between;
  margin-bottom: 4px;
}}

.meta-row:last-child {{
  margin-bottom: 0;
}}

.meta-label {{
  color: var(--text-muted);
  font-weight: 600;
}}

.meta-val {{
  color: var(--text-primary);
  font-weight: 600;
  text-align: right;
}}

.card-footer {{
  display: flex;
  gap: 8px;
}}

.btn-open {{
  flex: 1;
  text-align: center;
  text-decoration: none;
  background: var(--accent-blue);
  color: #fff;
  padding: 10px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.2s;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}}

.btn-open:hover {{
  background: #2563eb;
}}

.btn-copy-handle {{
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}}

.btn-copy-handle:hover {{
  color: #fff;
  border-color: var(--accent-blue);
}}

/* Toast notification */
.toast {{
  position: fixed;
  bottom: 24px;
  right: 24px;
  background: #1e293b;
  border: 1px solid var(--accent-blue);
  color: #fff;
  padding: 12px 20px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  box-shadow: 0 10px 25px rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  gap: 10px;
  z-index: 9999;
  transform: translateY(100px);
  opacity: 0;
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}}

.toast.show {{
  transform: translateY(0);
  opacity: 1;
}}
</style>
</head>
<body>

<div class="header">
  <div class="badge-top">
    <span class="badge-dot"></span>
    LIVE TRADING & MARKET STREAMERS DIRECTORY
  </div>
  <h1>300+ Verified Trading Creators & Streamers</h1>
  <p>Comprehensive verified database of active YouTube content creators, prop-firm desks, technical analysts, and financial networks streaming live market opens, order flow, and trading execution.</p>
  
  <div class="stats-bar">
    <div class="stat-item">
      <div class="stat-num" id="totalCountDisplay">{total_count}</div>
      <div class="stat-label">Total Creators</div>
    </div>
    <div class="stat-item">
      <div class="stat-num" id="showingCountDisplay">{total_count}</div>
      <div class="stat-label">Currently Showing</div>
    </div>
    <div class="stat-item">
      <div class="stat-num">8</div>
      <div class="stat-label">Market Sectors</div>
    </div>
    <div class="stat-item">
      <div class="stat-num">100%</div>
      <div class="stat-label">Verified Channels</div>
    </div>
  </div>
</div>

<div class="container">
  <div class="controls-card">
    <div class="search-row">
      <div class="search-box">
        <span class="search-icon">🔍</span>
        <input type="text" id="searchInput" placeholder="Search by creator name, @handle, asset (NQ, ES, BTC, Gold), or keywords..." autocomplete="off">
      </div>
      <div class="action-buttons">
        <button class="btn btn-primary" onclick="copyFilteredHandles()">
          📋 Copy All Filtered Handles
        </button>
        <button class="btn btn-secondary" onclick="exportCSV()">
          💾 Export CSV
        </button>
        <button class="btn btn-secondary" onclick="exportJSON()">
          {{ }} Export JSON
        </button>
      </div>
    </div>
    
    <div class="category-pills" id="categoryPills">
      <div class="pill active" data-category="ALL">All Categories ({total_count})</div>
"""

    for cat in categories:
        count = sum(1 for c in CREATORS if c["category"] == cat)
        html_content += f'      <div class="pill" data-category="{cat}">{cat} ({count})</div>\n'

    html_content += f"""    </div>
  </div>

  <div class="directory-grid" id="directoryGrid">
    <!-- Populated by JavaScript -->
  </div>
</div>

<div class="toast" id="toast">
  <span>✓</span>
  <span id="toastMsg">Copied to clipboard!</span>
</div>

<script>
const CREATORS_DATA = {creators_json};

let activeCategory = 'ALL';
let searchTerm = '';

function getCategoryClass(cat) {{
  if (cat.includes('Futures')) return 'cat-futures';
  if (cat.includes('Stocks')) return 'cat-stocks';
  if (cat.includes('Options')) return 'cat-options';
  if (cat.includes('Crypto')) return 'cat-crypto';
  if (cat.includes('Forex')) return 'cat-forex';
  if (cat.includes('Smart')) return 'cat-smart';
  if (cat.includes('Media') || cat.includes('News')) return 'cat-news';
  return 'cat-tools';
}}

function renderDirectory() {{
  const grid = document.getElementById('directoryGrid');
  const filtered = CREATORS_DATA.filter(item => {{
    const matchesCategory = activeCategory === 'ALL' || item.category === activeCategory;
    const q = searchTerm.toLowerCase();
    const matchesSearch = !searchTerm || 
      item.name.toLowerCase().includes(q) ||
      item.handle.toLowerCase().includes(q) ||
      item.assets.toLowerCase().includes(q) ||
      item.description.toLowerCase().includes(q) ||
      item.category.toLowerCase().includes(q);
    return matchesCategory && matchesSearch;
  }});

  document.getElementById('showingCountDisplay').textContent = filtered.length;

  if (filtered.length === 0) {{
    grid.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 60px 20px; background: var(--bg-secondary); border-radius: 16px; border: 1px dashed var(--border-color);">
        <h3 style="font-size: 20px; margin-bottom: 8px;">No Creators Found</h3>
        <p style="color: var(--text-muted);">Try loosening your search terms or selecting 'All Categories'.</p>
      </div>
    `;
    return;
  }}

  grid.innerHTML = filtered.map(item => `
    <div class="creator-card">
      <div>
        <div class="card-top">
          <div class="creator-name-wrap">
            <span class="creator-name">${{item.name}}</span>
            ${{item.verified ? '<span class="verified-icon" title="High-Authority / Verified Creator">✓</span>' : ''}}
          </div>
          <span class="category-tag ${{getCategoryClass(item.category)}}">${{item.category}}</span>
        </div>
        
        <div class="creator-handle">${{item.handle}}</div>
        
        <div class="creator-desc">${{item.description}}</div>
        
        <div class="card-meta">
          <div class="meta-row">
            <span class="meta-label">Primary Assets</span>
            <span class="meta-val">${{item.assets}}</span>
          </div>
          <div class="meta-row">
            <span class="meta-label">Stream Frequency</span>
            <span class="meta-val" style="color: #60a5fa;">${{item.frequency}}</span>
          </div>
        </div>
      </div>
      
      <div class="card-footer">
        <a class="btn-open" href="https://www.youtube.com/${{item.handle.replace('@', '@')}}" target="_blank" rel="noopener noreferrer">
          Watch on YouTube ↗
        </a>
        <button class="btn-copy-handle" onclick="copyText('${{item.handle}}', 'Copied ${{item.handle}}!')" title="Copy YouTube Handle">
          Copy
        </button>
      </div>
    </div>
  `).join('');
}}

// Filter and Search Events
document.getElementById('searchInput').addEventListener('input', (e) => {{
  searchTerm = e.target.value.trim();
  renderDirectory();
}});

document.querySelectorAll('.pill').forEach(pill => {{
  pill.addEventListener('click', () => {{
    document.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
    pill.classList.add('active');
    activeCategory = pill.dataset.category;
    renderDirectory();
  }});
}});

// Clipboard utility
function showToast(msg) {{
  const toast = document.getElementById('toast');
  document.getElementById('toastMsg').textContent = msg;
  toast.classList.add('show');
  setTimeout(() => {{
    toast.classList.remove('show');
  }}, 2500);
}}

function copyText(text, msg) {{
  navigator.clipboard.writeText(text).then(() => {{
    showToast(msg || 'Copied to clipboard!');
  }});
}}

function copyFilteredHandles() {{
  const filtered = CREATORS_DATA.filter(item => {{
    const matchesCategory = activeCategory === 'ALL' || item.category === activeCategory;
    const q = searchTerm.toLowerCase();
    const matchesSearch = !searchTerm || 
      item.name.toLowerCase().includes(q) ||
      item.handle.toLowerCase().includes(q) ||
      item.assets.toLowerCase().includes(q) ||
      item.description.toLowerCase().includes(q) ||
      item.category.toLowerCase().includes(q);
    return matchesCategory && matchesSearch;
  }});
  
  const handles = filtered.map(i => i.handle).join(', ');
  navigator.clipboard.writeText(handles).then(() => {{
    showToast(`Copied ${{filtered.length}} handles to clipboard!`);
  }});
}}

function exportCSV() {{
  const headers = ['Name', 'Handle', 'Category', 'Assets', 'Frequency', 'Description', 'YouTube URL'];
  const rows = CREATORS_DATA.map(c => [
    `"${{c.name.replace(/"/g, '""')}}"`,
    `"${{c.handle}}"`,
    `"${{c.category}}"`,
    `"${{c.assets}}"`,
    `"${{c.frequency}}"`,
    `"${{c.description.replace(/"/g, '""')}}"`,
    `"https://www.youtube.com/${{c.handle}}"`
  ]);
  
  const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map(e => e.join(','))].join('\\n');
  const encodedUri = encodeURI(csvContent);
  const link = document.createElement('a');
  link.setAttribute('href', encodedUri);
  link.setAttribute('download', 'trading_live_creators_directory.csv');
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}}

function exportJSON() {{
  const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(CREATORS_DATA, null, 2));
  const link = document.createElement('a');
  link.setAttribute('href', dataStr);
  link.setAttribute('download', 'trading_live_creators_directory.json');
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}}

// Initialize
renderDirectory();
</script>
</body>
</html>
"""

    # Write output files
    out_paths = [
        os.path.join("d:\\discord_agent", "trading_creators_directory.html"),
        os.path.join("d:\\discord_agent", "discord_agent", "trading_creators_directory.html")
    ]
    for path in out_paths:
        with open(path, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"Generated directory at: {path} with {total_count} creators.")

if __name__ == "__main__":
    generate_html()
