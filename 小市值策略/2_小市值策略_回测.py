
import pandas as pd  
import numpy as np
import backtrader as bt
import matplotlib.pyplot as plt  
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei'] # windows系统
# plt.rcParams['font.sans-serif'] = ['PingFang HK'] # mac系统
import statsmodels.api as sm
import matplotlib
import pickle
import os 
import pyfolio as pf
plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号
import warnings
warnings.filterwarnings("ignore")
matplotlib.use('Qt5Agg')
plt.switch_backend('Qt5Agg')

# tushare token：基础账号只有100积分，获取大量数据权限不够。
# 获取大量数据需要至少2000或5000积分的账号token，
# 可以官网充值买高积分token，也可以去第三方平台买，比如某鱼、某宝。
# 比如 某宝店铺【量化数据大全】
# https://shop481189186.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.46767dd6sDkdv3
# 如果token失效，需自行购买token。
import tushare as ts
token='2876ea85cb005fb5fa17c809a98174f2d5aae8b1f830110a5ead6211'
pro=ts.pro_api(token)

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

# 加载每日股票涨停、跌停数据
def stk_limit(day):
    file_name = 'data/stk_limit/' + day + '.pkl'
    if os.path.exists(file_name):
        df = pd.read_pickle(file_name)
    else:
        df = pro.stk_limit(trade_date = day)
        df.to_pickle(file_name)
    return df

# 获取每日基本面信息
def daily_basic(day):
    field = 'ts_code, trade_date, turnover_rate, volume_ratio, pe, pe_ttm, pb, \
        ps, ps_ttm, dv_ratio, dv_ttm, total_share, float_share, free_share, total_mv, circ_mv, close'
    file_name = 'data/daily_basic/' + day + '.pkl'    
    if os.path.exists(file_name):
        df = pd.read_pickle(file_name)
    else:
        df = pro.daily_basic(ts_code = '', trade_date = day, fields = field)   
        df.to_pickle(file_name)
    return df

# 我的策略
class strategy(bt.Strategy):
    def __init__(self):
        self.freq = 20 # 调仓频率，每20个交易日重新选一次股
        self.day = -1 # 当天运行时间，用于确定当日是否是调仓日
        self.order_list = [] # 记录以往订单
        self.buy_stocks_pre = [] # 记录上一期持仓
        self.trades = [] # 记录成交成功的历史订单
        
    def log(self, txt, dt=None):
        ''' 策略日志打印函数'''
        dt = dt or self.datas[0].datetime.date(0)
        print('%s, %s' % (dt.isoformat(), txt))
        
    def next_open(self):
        self.day += 1
        self.day = self.day%self.freq

        # 取消之前所下的没成交也未到期的订单
        if len(self.order_list) > 0:
            for od in self.order_list:
                self.cancel(od) # 如果订单未完成，则撤销订单
        self.order_list = [] #重置订单列表   
        
        # 获取当前的回测时间点
        dt = self.datas[0].datetime.date(0)       
        dt_str = dt.strftime('%Y%m%d')
        pre_day = g.trade_day[g.trade_day['cal_date']==dt_str]['pretrade_date'].values[0]

        # 查看今日持仓
        stk_hold = [d._name for d, pos in self.getpositions().items() if pos]
        
        ################ 检查昨天涨停、跌停的股票今天打开了没 #########################
        if len(stk_hold) > 0: 
            # 获取昨日的涨停、跌停股票列表
            limit_stk = []
            df_limit = stk_limit(pre_day)
            pre_close = daily_basic(pre_day)
            df_limit = df_limit.set_index('ts_code').reindex(index=stk_hold)
            pre_close = pre_close.set_index('ts_code').reindex(index=stk_hold)
            for stk in stk_hold:
                if pre_close.loc[stk, 'close'] == df_limit.loc[stk, 'up_limit'] or \
                    pre_close.loc[stk, 'close'] == df_limit.loc[stk, 'down_limit']:
                        limit_stk.append(stk) 
           
            # 看昨天涨停、跌停的股票今天打开了没
            limit_open_stk, limit_keep_up, limit_keep_down = [], [], []
            df_limit = stk_limit(dt_str)
            cur_close = daily_basic(dt_str)   
            df_limit = df_limit.set_index('ts_code').reindex(index=stk_hold)
            cur_close = cur_close.set_index('ts_code').reindex(index=stk_hold)           
            for stk in limit_stk:
                if cur_close.loc[stk, 'close'] < df_limit.loc[stk, 'up_limit'] and \
                    cur_close.loc[stk, 'close'] > df_limit.loc[stk, 'down_limit']:
                    limit_open_stk.append(stk)
                elif cur_close.loc[stk, 'close'] == df_limit.loc[stk, 'up_limit']:
                    limit_keep_up.append(stk)
                elif cur_close.loc[stk, 'close'] == df_limit.loc[stk, 'down_limit']:
                    limit_keep_down.append(stk)
                         
            if len(limit_open_stk): print(dt_str, '昨天封板今天打开的票卖出： ', limit_open_stk)
            if len(limit_keep_up): print(dt_str, '昨天封板的票今天涨停： ', limit_keep_up)
            if len(limit_keep_down): print(dt_str, '昨天封板的票今天跌停： ', limit_keep_down)
            
            # 卖出昨日涨停跌停今日打开的股票
            for stk in limit_open_stk:
                data = self.getdatabyname(stk)
                od = self.close(data=data)
                try: 
                    self.buy_stocks_pre.remove(stk)
                except:
                    pass
                self.order_list.append(od) # 记录卖出订单            
            
        ############################ 调仓日 ###################################
        if self.day%self.freq == 0: 
            print("------------------{} 为调仓日-------------------".format(dt))
            file_name = 'data/每日选股/' + dt_str + '_stks.pkl'
            with open(file_name, "rb") as file: 
                stock_list = pickle.load(file)        
            long_list = stock_list[:g.stk_num] # 该买的股票
                       
            # 对现有持仓中，调仓后不再继续持有的股票进行卖出平仓
            sell_stock = [i for i in self.buy_stocks_pre if i not in long_list]
            if len(sell_stock) > 0:
                for stk in sell_stock:
                    data = self.getdatabyname(stk)
                    od = self.close(data=data)
                    try: 
                        self.buy_stocks_pre.remove(stk)
                    except:
                        pass
                    self.order_list.append(od) # 记录卖出订单
                        
            # 买入需要持仓的股票 
            stk_hold = [d._name for d, pos in self.getpositions().items() if pos]
            stk_buy = [stk for stk in long_list if stk not in stk_hold]  
            
            if len(stk_buy) < 1: return

            psize = self.broker.getvalue()/g.stk_num # 平均每支股票份额
            for stock in stk_buy:    
                data = self.getdatabyname(stock)
                volume = (psize/data.close[0]//100)*100
                order = self.order_target_size(data=data, target=volume) 
                self.order_list.append(order)
            self.buy_stocks_pre = long_list # 保存此次调仓的股票列表        
            
        # 总结每天的持仓
        stk_hold = [d._name for d, pos in self.getpositions().items() if pos]
        stk_holdvolume = [pos.size for d, pos in self.getpositions().items() if pos]  
        g.df.loc[dt_str]['value_cal'] = self.broker.getcash() # 检查每日持仓数据对不对
        for i, stk in enumerate(stk_hold):
            g.df.loc[dt_str]['hold' + str(i+1)] = stk_hold[i]
            g.df.loc[dt_str]['vol'+ str(i+1)] = stk_holdvolume[i]
            g.df.loc[dt_str]['close' + str(i+1)] = self.getdatabyname(stk_hold[i]).close[0]
            g.df.loc[dt_str]['value_cal'] += stk_holdvolume[i]*self.getdatabyname(stk_hold[i]).close[0]  
        g.df.loc[dt_str]['cash'] = self.broker.getcash()
        g.df.loc[dt_str]['value'] = self.broker.getvalue()            

    def notify_trade(self, trade):
        if trade.isclosed:
            self.trades.append(trade.pnl)  # 记录盈亏金额

    def notify_order(self, order):
        # 未被处理的订单
        if order.status in [order.Submitted, order.Accepted]:
            return
        # 已经成交的订单
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                        'BUYY Done, Ref: %.0f, %s, Price:%.3f, Cost:%.1f, Comm %.1f, Size:%.0f' %
                        (order.ref,            # 订单编号
                         order.data._name,     # 股票名称
                         order.executed.price, # 成交价
                         order.executed.value, # 成交额
                         order.executed.comm, # 佣金
                         order.executed.size # 成交量
                         )) 
            elif order.issell():
                self.log('SELL Done, Ref: %.0f, %s, Price:%.3f, Cost:%.1f, Comm %.1f, Size:%.0f' %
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
    
    # 回测起止日期，可根据需求进行修改
    start_date, end_date = '20200101', '20250317'

    startcash = 400000 # 回测资金
    g.stk_num = 10 # 每次调仓，持仓多少只股票
        
    with open('data/daily_data_bt.pkl', "rb") as file:
        prices = pickle.load(file)
    
    # 交易日期
    trade_day = pro.trade_cal(exchange='', start_date=start_date, end_date=end_date)
    trade_day = trade_day[trade_day['is_open'] == 1]
    trade_day = trade_day.sort_values(by='cal_date', ascending=True)
    trade_day['nexttrade_date'] = trade_day['cal_date'].shift(-1)
    trade_day = trade_day[trade_day['cal_date']<=end_date]
    g.trade_day = trade_day
    
    # 创建一个df，用于存储每日的持仓结果
    col_names = [f"{prefix}{i}" for i in range(1, g.stk_num+1) for prefix in ['hold', 'vol', 'close']]
    col_names = col_names + ['cash', 'value', 'value_cal']
    g.df = pd.DataFrame(index=g.trade_day['cal_date'], columns = col_names)
    
    # 初始化cerebro回测系统设置                           
    cerebro = bt.Cerebro(cheat_on_open=True) 
    
    # 为了加快回测，仅考虑组合中用到的股票
    stocks_all = []
    for day in g.trade_day['cal_date']:
        file_name = 'data/每日选股/' + day + '_stks.pkl'
        with open(file_name, "rb") as file: 
            stock_list = pickle.load(file)  
        stocks_all += stock_list[:g.stk_num*2]             
    stocks_all = list(set(stocks_all))
    
    #将行情数据传入回测系统
    for stk in stocks_all:
        data = prices[stk]
        data = data.reindex(index=pd.to_datetime(g.trade_day['cal_date']))
        data = data[['open', 'high', 'low', 'close']].ffill()
        datafeed = bt.feeds.PandasData(dataname=data, 
                                       fromdate=data.index[0],
                                       todate=data.index[-1])
        cerebro.adddata(datafeed, name=stk)  
    print('adddata completed!')
    
    cerebro.broker.setcash(startcash) 
    # 设置交易手续费为 0.1%
    cerebro.broker.setcommission(commission=0.0001) 
    # 滑点：双边各 0.0001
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
    g.df.to_csv('每日持仓结果.csv')