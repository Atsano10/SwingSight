import { LineChart, Line, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { useState, useEffect } from 'react'
import { api } from '../lib/api.js'

// One entry per input in the settings modal
const FIELDS = [
    { key: 'accountBalance', label: 'Balance' },
    { key: 'riskPerTrade', label: 'Risk / Trade', step: 0.01 },
    { key: 'minRewardRisk', label: 'Reward / Risk', step: 0.1 },
    { key: 'maxOpenTrades', label: 'Max Trades' },
    { key: 'pullbackDays', label: 'Pullback Days' },
    { key: 'maShort', label: 'MA Short' },
    { key: 'maLong', label: 'MA Long' },
    { key: 'rsiMax', label: 'RSI(2) Max (0 = off)' },
    { key: 'atrStopMult', label: 'ATR Stop × (0 = off)', step: 0.25 },
    { key: 'useMarketFilter', label: 'Only if SPY > 200 MA', checkbox: true },
    { key: 'avoidEarnings', label: 'Skip Earnings', checkbox: true },
]

export default function Graph(){
    const [config, setConfig] = useState(null)        // saved settings from the server
    const [draft, setDraft] = useState(null)          // edits in the modal; null = modal closed
    const [balanceHistory, setBalanceHistory] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)
    const [saveError, setSaveError] = useState(null)

    useEffect(() => {
        Promise.all([api('/api/config'), api('/api/balance')])
            .then(([configData, balanceData]) => {
                setConfig(configData)
                setBalanceHistory(balanceData)
            })
            .catch(err => setError(`Couldn't load settings: ${err.message}`))
            .finally(() => setLoading(false))
    }, [])

    const openSettings = () => {
        if (!config) return
        setSaveError(null)
        setDraft(config)
    }

    const saveConfig = async () => {
        // Number inputs hold strings while typing; send numbers (checkboxes are already booleans).
        const body = Object.fromEntries(FIELDS.map(({ key, checkbox }) => [key, checkbox ? draft[key] : Number(draft[key])]))
        try {
            const saved = await api('/api/config', { method: 'POST', body })
            setConfig(saved)
            // The server records a balance point only when the balance changed.
            setBalanceHistory(await api('/api/balance'))
            setDraft(null)
        } catch (err) {
            setSaveError(err.message)
        }
    }

    return(
        <div className='portfolioContainer' onClick={openSettings}>
            <div className='graphHeader'>
                <div className='graphLabel'>Account Balance</div>
                <div className='graphBalance'>{config ? `$${config.accountBalance.toLocaleString()}` : '--'}</div>
            </div>
            {loading ? (
                <div className='loadingContainer'><div className='spinner' /></div>
            ) : error ? (
                <div className='graphEmpty'>{error}</div>
            ) : balanceHistory.length === 0 ? (
                <div className='graphEmpty'>No balance history yet</div>
            ) : (
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={balanceHistory} margin={{ top: 20, right: 90, bottom: 20, left: 10 }}>
                    <YAxis
                        orientation="right"
                        domain={['auto', 'auto']}
                        tickCount={3}
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#a0a0c0', fontSize: 12, dx: 20 }}
                        tickFormatter={(value) => `$${value}`}
                        width={60}
                    />
                    <Tooltip
                        contentStyle={{ backgroundColor: '#1a1a2e', border: '1px solid #3a3a5c', borderRadius: '8px', color: 'white' }}
                        formatter={(value) => [`$${value}`, 'Balance']}
                        labelFormatter={(label, payload) => payload?.[0]?.payload?.date ?? label}
                    />
                    <Line
                        dataKey="balance"
                        stroke="#b482ff"
                        strokeWidth={2}
                        dot={{ fill: '#b482ff', r: 4 }}
                    />
                </LineChart>
            </ResponsiveContainer>
            )}
            {draft && (
                // stopPropagation so this click doesn't bubble up to the container and reopen the modal
                <div className='modalOverlay' onClick={(e) => { e.stopPropagation(); setDraft(null) }}>
                    <div className='modal' onClick={(e) => e.stopPropagation()}>
                        <div className='modalTitle'>Graph Config Settings</div>
                        <div className='modalFields'>
                            {FIELDS.map(({ key, label, step, checkbox }) => (
                                <div className='modalField' key={key}>
                                    <label htmlFor={key}>{label}</label>
                                    {checkbox ? (
                                        <input
                                            id={key}
                                            type="checkbox"
                                            checked={draft[key]}
                                            onChange={(e) => setDraft({ ...draft, [key]: e.target.checked })}
                                        />
                                    ) : (
                                        <input
                                            id={key}
                                            type="number"
                                            step={step ?? 1}
                                            value={draft[key]}
                                            onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}
                                        />
                                    )}
                                </div>
                            ))}
                        </div>
                        {saveError && <div className='modalError'>{saveError}</div>}
                        <div className='modalButtons'>
                            <button className='modalClose' onClick={() => setDraft(null)}>Cancel</button>
                            <button className='modalSave' onClick={saveConfig}>Save</button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}
