
import pandas as pd  
import backtrader as bt
import matplotlib
import pickle
import matplotlib.pyplot as plt  
plt.rcParams['axes.unicode_minus'] = False  
import pyfolio as pf
import warnings
import statsmodels.api as sm
import numpy as np

warnings.filterwarnings("ignore")
matplotlib.use('Qt5Agg')
plt.switch_backend('Qt5Agg')

# 画图字体设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei'] # windows系统
# plt.rcParams['font.sans-serif'] = ['PingFang HK'] # mac系统

# tushare token：基础账号只有100积分，获取大量数据权限不够。
# 获取大量数据需要至少2000或5000积分的账号token，
# 可以官网充值买高积分token，也可以去第三方平台买，比如某鱼、某宝。
# 比如 某宝店铺【量化数据大全】
# https://shop481189186.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.46767dd6sDkdv3
# 如果token失效，需自行通过以上链接购买token
import tushare as ts
token='2876ea85cb005fb5fa17c809a98174f2d5aae8b1f830110a5ead6211'
pro=ts.pro_api(token)

# 全局变量
class _a():
    pass
g = _a()

# 分析函数
def analyzer(port_pnl, market_pnl, strategy, risk_free_rate=0.03):
    stats_index = ['策略收益', '策略年化收益', '超额收益','基准收益',
                   '阿尔法','贝塔','夏普比率','胜率','盈亏比','最大回撤','索提诺比率',
                   '日均超额收益','超额收益最大回撤','超额收益夏普比率','日胜率',
                   '盈利次数','亏损次数','信息比率','策略波动率','基准波动率']
    stats_all = pd.Series(index = stats_index, dtype='float64')
    
    # 用pyfolio包统计时间段的收益指标，包括累计收益、年化收益、夏普比率、最大回撤、索提诺比率
    perf_stats = pf.timeseries.perf_stats((port_pnl)).to_frame(name='all')
    perf_stats_market = pf.timeseries.perf_stats((market_pnl)).to_frame(name='all')

    # 回撤序列
    cumulative = (port_pnl + 1).cumprod()/(port_pnl[0]+1)
    max_return = cumulative.cummax()
    drawdown = (cumulative - max_return) / max_return
    
    cumulative_market = (market_pnl + 1).cumprod()/(market_pnl[0]+1)
    
    # beta
    X = sm.add_constant(market_pnl)  # 自变量：基准收益
    y = port_pnl                     # 因变量：策略收益
    model = sm.OLS(y, X).fit()
    beta = model.params[1]  # 斜率即beta  
            
    # alpha
    annualized_strategy_return = perf_stats.loc['Annual return'][0]
    annualized_market_return = perf_stats_market.loc['Annual return'][0]
    alpha = annualized_strategy_return - \
        (risk_free_rate + beta * (annualized_market_return - risk_free_rate))

    # 策略波动率
    port_volatility = np.sqrt(250*port_pnl.var(ddof=1))
    # 基准波动率
    market_volatility = np.sqrt(250*market_pnl.var(ddof=1))
    
    # 超额收益  
    daily_ratio_alpha = (1 + port_pnl) / (1 + market_pnl) - 1   
    # 日均超额收益
    AEI = daily_ratio_alpha.mean()
    # 超额收益最大回撤
    cumulative_alpha = (daily_ratio_alpha + 1).cumprod()/(daily_ratio_alpha[0] + 1)
    max_return_alpha = cumulative_alpha.cummax()
    maxdrawdown_alpha = np.min((cumulative_alpha - max_return_alpha) / max_return_alpha)   
    # 超额收益夏普比率
    perf_stats_alpha = pf.timeseries.perf_stats((daily_ratio_alpha)).to_frame(name='all')
    sharp_ratio_alpha = perf_stats_alpha.loc['Sharpe ratio'][0]
    
    # 日胜率
    daily_win = port_pnl > market_pnl  # 返回布尔序列（True表示跑赢）
    total_days = len(daily_win)
    win_days = daily_win.sum()  # True的个数即为赢的天数
    daily_win_rate = (win_days / total_days) 
    
    # 信息比率
    daily_stdv = (port_pnl - market_pnl).std()
    annualized_stdv = daily_stdv * np.sqrt(250)    
    information_ratio = \
        (perf_stats.loc['Annual return'][0] - perf_stats_market.loc['Annual return'][0])/annualized_stdv
    
    # 胜率、盈亏比、盈利次数、亏损次数
    wins = [x for x in strategy.trades if x > 0]  # 盈利交易
    losses = [x for x in strategy.trades if x <= 0] # 亏损交易
    total_trades = len(strategy.trades)
    win_rate = len(wins) / total_trades if total_trades > 0 else 0
    total_profit = sum(wins)
    total_loss = abs(sum(losses))
    profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')    
    
    stats_all.loc['策略收益'] = perf_stats.loc['Cumulative returns'][0]
    stats_all.loc['策略年化收益'] = perf_stats.loc['Annual return'][0]
    stats_all.loc['超额收益'] = cumulative_alpha[-1] - 1
    stats_all.loc['基准收益'] = perf_stats_market.loc['Cumulative returns'][0]
    stats_all.loc['阿尔法'] = alpha
    stats_all.loc['贝塔'] = beta
    stats_all.loc['夏普比率'] = perf_stats.loc['Sharpe ratio'][0]
    stats_all.loc['胜率'] = win_rate
    stats_all.loc['盈亏比'] = profit_factor
    stats_all.loc['最大回撤'] = abs(perf_stats.loc['Max drawdown'][0])
    stats_all.loc['索提诺比率'] = perf_stats.loc['Sortino ratio'][0]
    stats_all.loc['日均超额收益'] = AEI
    stats_all.loc['超额收益最大回撤'] = abs(maxdrawdown_alpha)
    stats_all.loc['超额收益夏普比率'] = sharp_ratio_alpha
    stats_all.loc['日胜率'] = daily_win_rate
    stats_all.loc['盈利次数'] = len(wins)
    stats_all.loc['亏损次数'] = len(losses)
    stats_all.loc['信息比率'] = information_ratio
    stats_all.loc['策略波动率'] = port_volatility
    stats_all.loc['基准波动率'] = market_volatility
    
    # plot
    fig, (ax0, ax1) = plt.subplots(1,2, gridspec_kw = {'width_ratios':[1, 6]}, figsize=(19,  8.93))
    # 定义格式
    percentage_fields = ['策略收益', '策略年化收益', '超额收益', '基准收益', 
                         '日均超额收益','最大回撤', '超额收益最大回撤']
    integer_fields = ['盈利次数', '亏损次数']
    
    # 格式化数据
    formatted_stats = []
    for index, value in stats_all.items():
        if pd.isna(value):
            formatted_stats.append((index, "NaN"))
        elif index in percentage_fields:
            formatted_stats.append((index, f"{value * 100:.2f}%"))
        elif index in integer_fields:
            formatted_stats.append((index, f"{int(value)}"))
        else:
            formatted_stats.append((index, f"{value:.3f}"))  
            
    # 创建表格数据
    table_data = [[item[0], item[1]] for item in formatted_stats]
    
    # 创建表格
    table = ax0.table(cellText=table_data,
                     colLabels=["指标", "数值"],
                     cellLoc="center",
                     loc="center",
                     colColours=["#f2f2f2", "#f2f2f2"])
    
    # 美化表头
    for (i, j), cell in table.get_celld().items():
        if i == 0:
            cell.set_text_props(fontweight="bold", color="black")
            cell.set_facecolor("#dcdcdc")
            cell.set_edgecolor("black")
        cell.set_edgecolor("lightgray")
        cell.set_linewidth(1.2)
    
    # 调整表格字体和大小
    table.auto_set_font_size(False)
    table.set_fontsize(12)
    table.scale(1.2, 1.9)  # 调大行间距       
    ax0.axis("off")
    
    # 绘制累计收益曲线
    ax2 = ax1.twinx()
    ax1.yaxis.set_ticks_position('right') # 将回撤曲线的 y 轴移至右侧
    ax2.yaxis.set_ticks_position('left') # 将累计收益曲线的 y 轴移至左侧
    # 绘制回撤曲线
    drawdown.plot.area(ax=ax1, label='策略回撤 (right)', rot=0, alpha=0.3, 
                       fontsize=13, grid=False)
    # 绘制累计收益曲线
    (cumulative).plot(ax=ax2, color='#F1C40F' , lw=3.0, label='策略收益 (left)', 
                      rot=0, fontsize=13, grid=False)
    # Ashare累计收益曲线
    (cumulative_market).plot(ax=ax2, color='red' , label='指数收益 (left)', 
                             rot=0, fontsize=13, grid=False)

    # 不然 x 轴留有空白
    ax2.set_xbound(lower=cumulative.index.min(), upper=cumulative.index.max())
    # 同时绘制双轴的图例
    h1,l1 = ax1.get_legend_handles_labels()
    h2,l2 = ax2.get_legend_handles_labels()
    plt.legend(h1+h2,l1+l2, fontsize=12, loc='upper left', ncol=1)
    fig.tight_layout() 
    plt.show()
    
    return stats_all
    
# 策略类
class strategy(bt.Strategy):
    def __init__(self):
        self.order_list = [] # 记录以往订单
        self.trades = [] # 记录成交成功的历史订单

    def log(self, txt, dt=None):
        ''' 策略日志打印函数'''
        dt = dt or self.datas[0].datetime.date(0)
        print('%s, %s' % (dt.isoformat(), txt))  # 这里是打印输出
        
    def next_open(self):
        # 在调仓之前，取消之前所下的没成交也未到期的订单
        if len(self.order_list) > 0:
            for od in self.order_list:
                self.cancel(od) # 如果订单未完成，则撤销订单
        self.order_list = [] #重置订单列表  

        dt = self.datas[0].datetime.date(0)       
        dt_str = dt.strftime('%Y%m%d')        
        # 今天需要持有的ETF
        stk_tohold = [g.etf_tohold[dt_str]]
        # 今日持有的ETF
        stk_hold = [d._name for d, pos in self.getpositions().items() if pos]
        # 今日需要买入的ETF
        stk_buy = [stk for stk in stk_tohold if stk not in stk_hold]
        # 今日需要卖出的ETF
        stk_sell = [stk for stk in stk_hold if stk not in stk_tohold]
        
        # 先卖后买
        if len(stk_sell)>0:
            for stk in stk_sell:
                data = self.getdatabyname(stk)
                od = self.close(data=data) 
                self.order_list.append(od)
        
        if len(stk_buy)>0:
            for stk in stk_buy:
                data = self.getdatabyname(stk)
                volume_tobuy = (self.broker.getvalue()*0.98/data.open[0]//100)*100
                od = self.order_target_size(data=data, target=volume_tobuy) 
                self.order_list.append(od)
            
        # 总结每天的持仓
        stk_hold = [d._name for d, pos in self.getpositions().items() if pos]
        stk_holdvolume = [pos.size for d, pos in self.getpositions().items() if pos]  
        if stk_hold: 
            g.df.loc[dt_str]['hold'] = stk_hold[0]
            g.df.loc[dt_str]['volume'] = stk_holdvolume[0]
            g.df.loc[dt_str]['close'] = self.getdatabyname(stk_hold[0]).close[0]
        g.df.loc[dt_str]['cash'] = self.broker.getcash()
        g.df.loc[dt_str]['value'] = self.broker.getvalue()
        
    def notify_trade(self, trade):
        if trade.isclosed:
            self.trades.append(trade.pnl)  # 记录盈亏金额
            
    def notify_order(self, order):
        # 未被处理的订单
        if order.status in [order.Submitted, order.Accepted]:
            return 
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                        '买单完成(BUY), 订单编号: %.0f, %s, 成交价:%.3f, 成交额:%.1f, 佣金 %.1f, 成交量:%.0f' %
                        (order.ref,            # 订单编号
                         order.data._name,     # 股票名称
                         order.executed.price, # 成交价
                         order.executed.value, # 成交额
                         order.executed.comm, # 佣金
                         order.executed.size # 成交量
                         )) 
            elif order.issell():
                self.log('卖单完成(SELL), 订单编号: %.0f, %s, 成交价:%.3f, 成交额:%.1f, 佣金 %.1f, 成交量:%.0f' %
                            (order.ref,
                             order.data._name,
                             order.executed.price,
                             order.executed.value,
                             order.executed.comm,
                             order.executed.size
                             ))
        # 未成交的订单
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log('Order Canceled/Margin/Rejected, Ref: %.0f, %s, Price:%.3f, Cost:%.1f, Comm %.1f, Size:%.0f' % 
                     (order.ref,
                      order.data._name, 
                      order.executed.price, 
                      order.executed.value,
                      order.executed.comm, 
                      order.executed.size))


if __name__ == '__main__':
    
    # 回测起止日期，这里的起止日期也可以根据需要修改
    start_date, end_date = '20180101', '20250324'

    # 回测初始资金
    startcash = 100000
    # 交易日
    trade_day = pro.trade_cal(exchange='', start_date=start_date, end_date=end_date)
    trade_day = trade_day[trade_day['is_open'] == 1]
    g.trade_day = trade_day.sort_values(by='cal_date', ascending=True)

    # 初始化变量，用于储存每日持仓信息
    g.df = pd.DataFrame(index=g.trade_day['cal_date'], columns = ['hold','volume','close','cash', 'value'])
    g.etf_tohold = pd.read_pickle('data_ts/etf_tohold.pkl')
        
    # 初始化cerebro回测系统设置  
    cerebro = bt.Cerebro(cheat_on_open=True) 

    #将行情数据传入回测系统
    with open('data_ts/daily_data_ETF_bt.pkl', "rb") as file:
        prices = pickle.load(file)   
    etf_libs = list(prices.keys())
    for code in etf_libs:
        data = prices[code]
        data = data.reindex(index=pd.to_datetime(g.trade_day['cal_date']))
        data = data[['open', 'high', 'low', 'close']].ffill()
        datafeed = bt.feeds.PandasData(dataname=data, 
                                    fromdate=data.index[0],
                                    todate=data.index[-1])
        cerebro.adddata(datafeed, name=code)  
    print('adddata completed!')

    # 设置初始资金
    cerebro.broker.setcash(startcash) 
    # 设置交易手续费（佣金）为万1，ETF交易无印花税、过户费等。
    cerebro.broker.setcommission(commission=0.0001) 
    # 滑点：暂设为万1
    cerebro.broker.set_slippage_perc(perc=0.0001)

    # 将交易策略加载到回测系统中
    cerebro.addstrategy(strategy) 
    cerebro.addanalyzer(bt.analyzers.TimeReturn, _name='_TimeReturn')
    result = cerebro.run()

    # 提取收益序列
    pnl = pd.Series(result[0].analyzers._TimeReturn.get_analysis())
    
    # 基准指数收益
    Ashare = pro.index_daily(**{'ts_code':'000300.SH', 
                            'trade_date': "", 
                            'start_date': start_date, 
                            'end_date': end_date, 
                            'limit':"", 
                            'offset':""}, 
                        field=['ts_code', 'trade_date', 'close', 
                                'pre_close', 'pct_chg'])  
    Ashare.index = pd.to_datetime(Ashare.trade_date)
    Ashare = Ashare.sort_index(axis=0)
    Ashare = Ashare['pct_chg']/100

    # 分析结果
    stats_all = analyzer(pnl, Ashare, result[0])
    g.df.to_csv('回测结果汇总.csv')

    