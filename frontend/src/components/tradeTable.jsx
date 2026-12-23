import { useData } from '../context/dataContext.jsx'

// "2026-12-23" -> "Wed, Dec 23" (parsed as a local date, not UTC midnight)
function formatScanDate(isoDate) {
    const [y, m, d] = isoDate.split('-').map(Number)
    return new Date(y, m - 1, d).toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' })
}

export default function Table(){
    const { scanResults, loading, error } = useData()
    // scan-results come back newest first, so the first row's date is the latest scan
    const latestDate = scanResults[0]?.date
    const signals = scanResults.filter(s => s.date === latestDate)

    if (loading) return <div className='loadingContainer'><div className='spinner' /></div>
    if (error) return <div className='noSignals'>{error}</div>
    if (signals.length === 0) return <div className='noSignals'>No trade signals yet</div>

    return(
        <>
            <div className='scanDateHeader'>Signals from {formatScanDate(latestDate)}</div>
            {signals.map(signal => (
                <div className='signal' key={signal.ticker}>
                    <div className='signalTicker'>
                        {signal.ticker}
                    </div>
                    <div className='signalField'>
                        <span className='signalLabel'>Entry</span>
                        <span className='signalValue'>{signal.entry}</span>
                    </div>
                    <div className='signalField'>
                        <span className='signalLabel'>Stop</span>
                        <span className='signalValue'>{signal.stop}</span>
                    </div>
                    <div className='signalField'>
                        <span className='signalLabel'>Target</span>
                        <span className='signalValue'>{signal.target}</span>
                    </div>
                    <div className='signalField'>
                        <span className='signalLabel'>Shares</span>
                        <span className='signalValue'>{signal.shares}</span>
                    </div>
                </div>
            ))}
        </>
    )
}
