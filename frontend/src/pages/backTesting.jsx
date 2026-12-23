import { useState } from 'react'
import { useData } from '../context/dataContext.jsx'

// WIN green, LOSS red, EXPIRED/pending neutral
function outcomeClass(outcome) {
    if (outcome === 'WIN') return 'analysisValue Win'
    if (outcome === 'LOSS') return 'analysisValue Loss'
    return 'analysisValue'
}

// Stats over closed trades. Drawdown = biggest drop in cumulative P&L from a previous high.
function summarize(trades) {
    const pls = [...trades]
        .sort((a, b) => a.exitDate.localeCompare(b.exitDate))
        .map(t => t.profitLoss || 0)
    const gains = pls.filter(p => p > 0).reduce((a, b) => a + b, 0)
    const lossSum = -pls.filter(p => p < 0).reduce((a, b) => a + b, 0)

    let equity = 0, peak = 0, maxDrawdown = 0
    for (const p of pls) {
        equity += p
        peak = Math.max(peak, equity)
        maxDrawdown = Math.max(maxDrawdown, peak - equity)
    }

    const total = gains - lossSum
    return {
        wins: trades.filter(t => t.outcome === 'WIN').length,
        losses: trades.filter(t => t.outcome === 'LOSS').length,
        totalPL: total.toFixed(2),
        winRate: pls.length ? `${(100 * pls.filter(p => p > 0).length / pls.length).toFixed(1)}%` : '--',
        avgPL: pls.length ? `$${(total / pls.length).toFixed(2)}` : '--',
        profitFactor: lossSum > 0 ? (gains / lossSum).toFixed(2) : '--',
        maxDrawdown: `$${maxDrawdown.toFixed(2)}`,
    }
}

export default function Analysis(){
    const { backtests, scanResults, loading, error } = useData()
    const [activeTab, setActiveTab] = useState('backtests')
    const isLive = activeTab === 'live'

    const groupedByDate = scanResults.reduce((acc, signal) => {
        if (!acc[signal.date]) acc[signal.date] = []
        acc[signal.date].push(signal)
        return acc
    }, {})

    const resolvedBacktests = backtests.filter(t => t.outcome !== 'OPEN')
    const resolvedLive = scanResults.filter(s => s.outcome)
    const { wins, losses, totalPL, winRate, avgPL, profitFactor, maxDrawdown } = summarize(isLive ? resolvedLive : resolvedBacktests)
    const totalTrades = isLive ? scanResults.length : resolvedBacktests.length

    return(
        <main>
            <div className='summary'>
                <div className='summaryCard totalTrades'>
                    <div className='summaryLabel'>{isLive ? 'Total Signals' : 'Total Trades'}</div>
                    <div className='summaryValue'>{totalTrades}</div>
                </div>
                <div className='summaryCard wins'>
                    <div className='summaryLabel'>Wins</div>
                    <div className='summaryValue'>{wins}</div>
                </div>
                <div className='summaryCard losses'>
                    <div className='summaryLabel'>Losses</div>
                    <div className='summaryValue'>{losses}</div>
                </div>
                <div className='summaryCard pnl'>
                    <div className='summaryLabel'>{isLive ? 'Resolved P&L' : 'Total P&L'}</div>
                    <div className='summaryValue'>${totalPL}</div>
                </div>
            </div>
            <div className='summary'>
                <div className='summaryCard totalTrades'>
                    <div className='summaryLabel'>Win Rate</div>
                    <div className='summaryValue'>{winRate}</div>
                </div>
                <div className='summaryCard totalTrades'>
                    <div className='summaryLabel'>Avg / Trade</div>
                    <div className='summaryValue'>{avgPL}</div>
                </div>
                <div className='summaryCard totalTrades'>
                    <div className='summaryLabel'>Profit Factor</div>
                    <div className='summaryValue'>{profitFactor}</div>
                </div>
                <div className='summaryCard totalTrades'>
                    <div className='summaryLabel'>Max Drawdown</div>
                    <div className='summaryValue'>{maxDrawdown}</div>
                </div>
            </div>

            <div className='analysisContainer'>
                <div className='tabBar'>
                    <button
                        className={`tabButton ${!isLive ? 'tabActive' : ''}`}
                        onClick={() => setActiveTab('backtests')}
                    >
                        Backtests
                    </button>
                    <button
                        className={`tabButton ${isLive ? 'tabActive' : ''}`}
                        onClick={() => setActiveTab('live')}
                    >
                        Live Results
                    </button>
                </div>

                {loading ? (
                    <div className='loadingContainer'><div className='spinner' /></div>
                ) : error ? (
                    <p className='noData'>{error}</p>
                ) : isLive ? (
                    Object.keys(groupedByDate).length === 0 ? (
                        <p className='noData'>No scan results yet</p>
                    ) : (
                        Object.entries(groupedByDate).map(([date, signals]) => (
                            <div key={date}>
                                <div className='scanDateHeader'>{date}</div>
                                {signals.map(signal => (
                                    <div className='analysis' key={signal.ticker + date}>
                                        <div className='analysisField'>
                                            <span className='analysisTicker'>{signal.ticker}</span>
                                        </div>
                                        <div className='analysisField'>
                                            <span className='analysisLabel'>Entry</span>
                                            <span className='analysisValue'>${signal.entry}</span>
                                        </div>
                                        <div className='analysisField'>
                                            <span className='analysisLabel'>Stop</span>
                                            <span className='analysisValue'>${signal.stop}</span>
                                        </div>
                                        <div className='analysisField'>
                                            <span className='analysisLabel'>Target</span>
                                            <span className='analysisValue'>${signal.target}</span>
                                        </div>
                                        <div className='analysisField'>
                                            <span className='analysisLabel'>Shares</span>
                                            <span className='analysisValue'>{signal.shares}</span>
                                        </div>
                                        <div className='analysisField'>
                                            <span className='analysisLabel'>Fill</span>
                                            <span className='analysisValue'>{signal.fillPrice ? `$${signal.fillPrice}` : '--'}</span>
                                        </div>
                                        <div className='analysisField'>
                                            <span className='analysisLabel'>P&L</span>
                                            <span className={outcomeClass(signal.outcome)}>
                                                {signal.outcome ? `$${signal.profitLoss}` : 'Pending'}
                                            </span>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ))
                    )
                ) : resolvedBacktests.length === 0 ? (
                    <p className='noData'>No backtest trades for the current settings</p>
                ) : resolvedBacktests.map(trade => (
                    <div className='analysis' key={trade.ticker + trade.entryDate}>
                        <div className='analysisField'>
                            <span className='analysisTicker'>{trade.ticker}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Entry Date</span>
                            <span className='analysisValue'>{trade.entryDate}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Signal</span>
                            <span className='analysisValue'>${trade.entry}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Fill</span>
                            <span className='analysisValue'>${trade.fillPrice}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Stop</span>
                            <span className='analysisValue'>${trade.stop}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Target</span>
                            <span className='analysisValue'>${trade.target}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Shares</span>
                            <span className='analysisValue'>{trade.shares}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Exit Date</span>
                            <span className='analysisValue'>{trade.exitDate}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Exit Price</span>
                            <span className='analysisValue'>${trade.exitPrice}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>Outcome</span>
                            <span className={outcomeClass(trade.outcome)}>{trade.outcome}</span>
                        </div>
                        <div className='analysisField'>
                            <span className='analysisLabel'>P&L</span>
                            <span className='analysisValue'>${trade.profitLoss}</span>
                        </div>
                    </div>
                ))}
            </div>
        </main>
    )
}
