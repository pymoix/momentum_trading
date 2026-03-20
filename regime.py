import os
import pandas as pd
import numpy as np
import sys
import matplotlib.pyplot as plt
import collections
from matplotlib.pyplot import savefig
from bokeh.io import output_file, show #, vplot
from bokeh.plotting import figure
#from bokeh.charts import Bar, output_file, show
from pylab import pcolor, show, colorbar, xticks, yticks
from openpyxl import load_workbook
import pyodbc

def tree():
    return collections.defaultdict(tree)

def show_graph():
    plt.show()
    return
'''
# CONNECTION STRINGS AND TEMP FOLDER
con_altbeta = pyodbc.connect('DRIVER={SQL Server};SERVER=swcapf7250PV;DATABASE=AltBeta;Integrated Security=true;')
con_bbdata = pyodbc.connect('DRIVER={SQL Server};SERVER=swcapf7250PV;DATABASE=BBData;Integrated Security=true;')
tmpfolder = 'C:\\Temp\\'
'''

#path = 'H:\\Daten\\ARP\\Portfolio Construction\\Regimes\\'
path = 'D:\\Education & Research\\Programming\\Python\\Tests GTAA\\TestNewEnvironment\\Old Test_ data Davide\\'

path_input = path +  'input\\'
path_output =  path + 'tests\\'
#file_prices =  'AGX_return.csv'
file_prices =  'AGX_return_simple.csv'
#file_prices =  'ASF_return.csv'
file_regimes ='Regimes.csv'
#file_regimes ='RegimesWeekly.csv'
Nbr_of_period_per_year = 12

temp = pd.read_csv(path_input + file_prices, delimiter=",", header=[0, 1])
temp = temp.set_index(temp.columns.values[0])
correctedDates = pd.to_datetime(temp.index.values, format='%d/%m/%Y')
daily_orig = pd.DataFrame(temp.values, index=correctedDates)
daily_orig.columns = temp.columns
daily_orig = daily_orig.replace(' #N/A N/A ', np.NaN)
for column in daily_orig.columns:
    daily_orig[column] = pd.to_numeric(daily_orig[column])
daily_orig.columns.names = ['Style', 'Strategy']
daily_orig.index.name = 'Date'

temp = pd.read_csv(path_input + file_regimes, delimiter= ",", header=[0,1]) #dont really know why delimiter is ; checked excel configuration
temp = temp.set_index(temp.columns.values[0])
correctedDates = pd.to_datetime(temp.index.values, format = '%d/%m/%Y')
regime_filters = pd.DataFrame(temp.values, index = correctedDates)
regime_filters.columns = temp.columns
regime_filters= regime_filters.replace(' #N/A N/A ', np.NaN)
for column in regime_filters.columns:
    regime_filters[column] = pd.to_numeric(regime_filters[column])
regime_filters.columns.names = ['portfolio','regime']
regime_filters.index.name = 'Date'
'''
# GET ALL STRATEGIES INSIDE A PROGRAM VERSION
programs_list = ['ProgramGRE_20180924', 'ProgramALV_20170501', 'ProgramCON_20180924','ProgramMOM_20180701', 'ProgramTAC_20170701']
#
query = f"""SELECT ID AS StrategyVersionID, Acronym, Style, ContinuousAcronym, ContinuousName
            FROM (SELECT DISTINCT ([StrategyVersionID]) 
                 FROM [Proforma].[ProgramPerfo]
                 WHERE [ProgramVersionID] IN (SELECT ID 
                                              FROM [Proforma].[ProgramVersion] 
                                              WHERE [Acronym] IN ({str(programs_list)[1:-1]}))) f
            JOIN [Proforma].[StrategyVersion] v ON f.StrategyVersionID=v.ID
            ORDER BY Style"""
#
strategy_versions = pd.read_sql(query, con_altbeta)
# strategy_versions.to_csv(f"{tmpfolder}Current_strategy_versions.csv")


# GET NET RETURNS OF ALL STRATEGIES INSIDE A PROGRAM VERSION
results = []
for strat_index, strat_row in strategy_versions.iterrows():
    query = f"""SELECT MIN(StrategyVersionID) AS StrategyVersionID, CAST(MIN(AsOfDate) AS DATE) AS AsOfDate, 
                SUM((ReturnGross + ((SlippageBps + sp.FeeBps) / 10000))) AS NetReturn
                FROM [Proforma].[StrategyPerfo] sp 
                WHERE [StrategyVersionID]={strat_row['StrategyVersionID']} GROUP BY AsOfDate ORDER BY AsOfDate"""
    tbl_cnt = pd.read_sql(query, con_altbeta)
    results.append(tbl_cnt)
#
strategy_versions_ts = pd.concat(results)
strategy_versions_ts['StrategyVersionID'] = strategy_versions_ts['StrategyVersionID'].apply(int)
strategy_versions_ts = strategy_versions_ts.merge(strategy_versions, how='left', on='StrategyVersionID')
pivot_strs = strategy_versions[strategy_versions['Style'] != 'Special']
strategy_returns = strategy_versions_ts.pivot(index='AsOfDate', columns='Acronym', values= 'NetReturn')
strategy_returns.index.name = 'Date'
strategy_returns.columns = pd.MultiIndex.from_arrays([pivot_strs['Style'], pivot_strs['ContinuousName']])
strategy_returns.columns.names= ['Style', 'Strategy']

#strategy_returns.columns = pd.MultiIndex.from_arrays([pivot_strs['Style'], pivot_strs['ContinuousName'], pivot_strs['Acronym']])
'''
strategy_returns = daily_orig #provisory...
# strategy_versions_ts.to_csv(f"{tmpfolder}Current_strategy_versions_returns.csv")

return_regimes  = pd.merge_asof(strategy_returns,regime_filters, left_index=True, right_index=True)
#return_regimes = strategy_returns.join(regime_filters)
#return_regimes= pd.DataFrame(return_regimes.values, index=return_regimes.index, columns=return_regimes.columns)
#return_regimes.iloc[0]['Regime'] = [1.0,1.0,1.0,0.0] ##monthly data for the regimes, setting manually the first date
#return_regimes = return_regimes.ffill() #monthly data for the regimes, filling forward nana

portfolios = return_regimes.columns.levels[0].values
itemindex = np.where(portfolios=='Regime')
portfolios = np.delete(portfolios,itemindex)
selected_portfolio = portfolios[0]
type_of_regimes = return_regimes['Regime'].columns.values
selected_regime = type_of_regimes[2]
regimes = np.sort(return_regimes['Regime'][selected_regime].unique())

regimes_df =tree()
regimes_stat = tree()
for i in regimes:
    regimes_df['regime_'+ str(int(i))]= return_regimes[return_regimes['Regime'][selected_regime]==i]
    regimes_df['regime_'+ str(int(i))] = regimes_df['regime_'+ str(int(i))].drop('Regime', axis = 1, level=0)
    #print(regimes_df['regime_'+ str(int(i))].head())
    regimes_df['regime_'+ str(int(i))] = regimes_df['regime_'+ str(int(i))].reset_index(drop = True) #removing the time index becasue meaningless
    #regimes_stat['regime_'+ str(int(i))] ['an_ret']=(1+ (regimes_stat['regime_'+ str(int(i))].describe().loc['mean'])**252)-1
    regimes_stat['regime_'+ str(int(i))] = pd. DataFrame(index=daily_orig.columns)
    regimes_obs_nbr = regimes_df['regime_'+ str(int(i))].describe().loc['count']
    regimes_stat['regime_'+ str(int(i))]['ann_ret']=(np.cumprod(1+regimes_df['regime_'+ str(int(i))]).iloc[-1:,:]**(Nbr_of_period_per_year/regimes_obs_nbr)-1).T.values
    regimes_stat['regime_'+ str(int(i))]['ann_vol']=(regimes_df['regime_'+ str(int(i))].describe().loc['std']*np.sqrt(Nbr_of_period_per_year)).T.values
    regimes_stat['regime_'+ str(int(i))]['sharpe']=((np.cumprod(1+regimes_df['regime_'+ str(int(i))]).iloc[-1:,:]**(Nbr_of_period_per_year/regimes_obs_nbr)-1)/(regimes_df['regime_'+ str(int(i))].describe().loc['std']*np.sqrt(Nbr_of_period_per_year))).T.values

import seaborn as sns
plt.style.use('ggplot')
plt.style.use('seaborn-dark-palette')
palette = plt.get_cmap('Set1')
select_stat = 'sharpe' # 'ann_ret' 'ann_vol' 'sharpe'
for portfolio in portfolios:
    i=0
    fig = plt.figure()
    max_val= 0.0
    min_val = 0.0
    for state in regimes:
        max_val = max(regimes_stat['regime_'+ str(int(state))][select_stat][portfolio].max(),max_val)
        min_val = min(regimes_stat['regime_'+ str(int(state))][select_stat][portfolio].min(),min_val)
    for state in regimes:
    #print(regimes_stat['regime_'+ str(int(state))]['sharpe'])
        #ax = plt.subplot(4,1,i+1)
        #fig.add_subplot(len(regimes),1,i+1)
        plt.subplot(len(regimes),1, i+1)
        ax = plt.gca()
        #num_lines = len(regimes_stat['regime_'+ str(int(state))][select_stat][portfolio])
        plt.xlabel(select_stat)
        plt.title(file_prices + ' '+ portfolio + ' '+ selected_regime+' '+ str(int(state)))
        nbr_colors = len(regimes_stat['regime_'+ str(int(state))][select_stat][portfolio])
        regimes_stat['regime_'+ str(int(state))][select_stat][portfolio].plot(kind='barh', stacked=False)#,color=[plt.cm.Paired(np.arange(5))])
        #ax = regimes_stat['regime_'+ str(int(state))][select_stat][portfolio].plot.bar(kind='barh', stacked=False,color=palette(i))
        ax.set_xlim(min_val, max_val)
        i = i+1
#plt.show()

def correlation_matrix(data_correl, title_correl, labels_correl):
    import numpy as np
    from matplotlib import pyplot as plt
    from matplotlib import cm as cm

    fig = plt.figure()
    ax = fig.add_subplot(111)
    cmap = cm.get_cmap('seismic', 30)
    cax = ax.imshow(data_correl, interpolation="nearest", cmap=cmap)
    ax.grid(True)
    plt.title(title_correl)
    labels=labels_correl
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    # Add colorbar, make sure to specify tick locations to match desired ticklabels
    cbar = fig.colorbar(cax, ticks=[-1, -0.8, -0.6,-0.4,-0.2,0,0.2,0.4,0.6,0.8,1])
    #plt.show()

'''
#labels_correl = return_regimes['Carry'].columns.values
labels_correl = return_regimes.columns.values
#labels_correl = labels_correl[:len(labels_correl)-1] #removing the last element 'State'
labels_correl
#doesn't work with states_returns, i.e. with a "groubby" df
states_returns_short ={}
data_correl_pearson ={}
data_correl_kendall ={}
data_correl_spearman ={}
#states_returns_short[0] = daily_orig_filter_f['Carry'].copy()
#states_returns_short[0]= states_returns_short[0].drop(['State'], axis=1)
for state in regimes:
    #states_returns_short[state] = states_returns['Sate'= state]
    states_returns_short[state] = regimes_df['regime_'+ str(int(state))]#['Carry']
    #states_returns_short[state]= states_returns_short[state].drop(['State'], axis=1)
    #print states_returns_short_series
    data_correl_pearson[state] = states_returns_short[state].corr('pearson')
    correlation_matrix(data_correl_pearson[state], 'Correlation_matrix_Pearson_State_'+str(state),labels_correl)
    data_correl_pearson[state].to_excel('Correlation_matrix_Pearson_State_'+str(state)+'.xls', sheet_name="Pearson_State"+str(state))
    data_correl_kendall[state] = states_returns_short[state].corr('kendall')
    correlation_matrix(data_correl_kendall[state], 'Correlation_matrix_Kendall_State_'+str(state),labels_correl)
    data_correl_kendall[state].to_excel('Correlation_matrix_Kendall_State_'+str(state)+'.xls', sheet_name="Kendall_State"+str(state))
    data_correl_spearman[state] = states_returns_short[state].corr('spearman')
    correlation_matrix(data_correl_spearman[state], 'Correlation_matrix_Spearman_State_'+str(state),labels_correl)
    data_correl_spearman[state].to_excel('Correlation_matrix_Spearman_State_'+str(state)+'.xls', sheet_name="Spearman_State"+str(state))
'''
plt.show()
