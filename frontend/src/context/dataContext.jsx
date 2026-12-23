import { createContext, useContext, useState, useEffect } from 'react'
import { api } from '../lib/api.js'

const DataContext = createContext()

export function DataProvider({ children }) {
    const [scanResults, setScanResults] = useState([])
    const [backtests, setBacktests] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)

    useEffect(() => {
        Promise.all([api('/api/backtests'), api('/api/scan-results')])
            .then(([backtestData, scanData]) => {
                setBacktests(backtestData)
                setScanResults(scanData)
            })
            .catch(err => setError(`Couldn't load data from the server: ${err.message}`))
            .finally(() => setLoading(false))
    }, [])

    return (
        <DataContext.Provider value={{ scanResults, backtests, loading, error }}>
            {children}
        </DataContext.Provider>
    )
}

export function useData() {
    return useContext(DataContext)
}
