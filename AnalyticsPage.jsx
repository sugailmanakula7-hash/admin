import { useState, useEffect } from 'react'
import { toast } from 'react-hot-toast'
import { TrendingUp, MessageSquare, Award, Activity, RefreshCw } from 'lucide-react'
import CountUp from 'react-countup'
import { analysisService } from '../services/reviewService'
import { SentimentDonut, ProductBarChart, TrendAreaChart } from '../components/charts/ChartComponents'
import { SentimentBadge, Spinner, Skeleton } from '../components/ui/UIComponents'

const WINDOWS = [7, 14, 30, 90]

export default function AnalyticsPage() {
  const [insights, setInsights] = useState(null)
  const [loading,  setLoading]  = useState(true)
  const [days,     setDays]     = useState(30)

  const fetchInsights = async (d) => {
    setLoading(true)
    try {
      const data = await analysisService.getInsights(d)
      setInsights(data)
    } catch (err) {
      toast.error(err.displayMessage || 'Failed to load insights.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchInsights(days) }, [days])

  const overall = insights?.overall ?? { positive: 0, negative: 0, neutral: 0 }
  const total   = insights?.total_reviews ?? 0
  const posRate = total ? ((overall.positive / total) * 100).toFixed(1) : 0
  const negRate = total ? ((overall.negative / total) * 100).toFixed(1) : 0

  return (
    <div className="max-w-5xl mx-auto px-4 py-10 page-enter">

      {/* Header */}
      <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
        <div>
          <h1 className="font-display font-bold text-2xl text-white">Analytics</h1>
          <p className="text-sm text-white/40 font-body mt-0.5">
            Sentiment intelligence across your review corpus
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Days selector */}
          <div className="flex gap-1">
            {WINDOWS.map(d => (
              <button
                key={d}
                onClick={() => setDays(d)}
                className={`px-3 py-1.5 rounded-lg text-xs font-display font-semibold
                            transition-all border
                            ${days === d
                              ? 'bg-[rgba(0,229,255,0.08)] text-accent-cyan border-[rgba(0,229,255,0.2)]'
                              : 'border-[var(--border)] text-white/35 hover:text-white/60'
                            }`}
              >
                {d}d
              </button>
            ))}
          </div>

          <button onClick={() => fetchInsights(days)} disabled={loading}
            className="btn-ghost p-2">
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {loading && !insights ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="card space-y-2">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-8 w-16" />
              <Skeleton className="h-2.5 w-12" />
            </div>
          ))}
        </div>
      ) : (
        <>
          {/* Stat cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
            {[
              {
                label: 'Total Reviews', icon: MessageSquare,
                value: total, accent: 'cyan',
                sub: `last ${days} days`,
              },
              {
                label: 'Positive Rate', icon: TrendingUp,
                value: `${posRate}%`, accent: 'emerald',
                sub: `${overall.positive} reviews`,
              },
              {
                label: 'Negative Rate', icon: Activity,
                value: `${negRate}%`, accent: 'rose',
                sub: `${overall.negative} reviews`,
              },
              {
                label: 'Products', icon: Award,
                value: insights?.products?.length ?? 0, accent: 'violet',
                sub: 'tracked products',
              },
            ].map(({ label, icon: Icon, value, accent, sub }) => {
              const colors = {
                cyan: '#00e5ff', emerald: '#10b981',
                rose: '#f43f5e', violet: '#a855f7',
              }
              return (
                <div key={label} className="stat-card">
                  <div className="flex items-start justify-between">
                    <span className="text-[10px] font-body text-white/35 uppercase tracking-wider">{label}</span>
                    <Icon className="w-3.5 h-3.5" style={{ color: colors[accent] }} />
                  </div>
                  <span className="text-3xl font-display font-bold" style={{ color: colors[accent] }}>
                    {typeof value === 'number'
                      ? <CountUp end={value} duration={1.2} />
                      : value}
                  </span>
                  <span className="text-xs text-white/30 font-body">{sub}</span>
                </div>
              )
            })}
          </div>

          {/* Charts row */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">

            {/* Donut */}
            <div className="card">
              <h3 className="font-display font-semibold text-sm text-white/70 mb-4">
                Sentiment Distribution
              </h3>
              {total > 0
                ? <SentimentDonut data={overall} />
                : <p className="text-xs text-white/25 text-center py-10">No data yet</p>
              }
            </div>

            {/* Product bar */}
            <div className="card">
              <h3 className="font-display font-semibold text-sm text-white/70 mb-4">
                Product Comparison
              </h3>
              {insights?.products?.length > 0
                ? <ProductBarChart data={insights.products} />
                : <p className="text-xs text-white/25 text-center py-10">No data yet</p>
              }
            </div>
          </div>

          {/* Trend chart */}
          <div className="card mb-4">
            <h3 className="font-display font-semibold text-sm text-white/70 mb-4">
              Sentiment Trend — last {days} days
            </h3>
            {insights?.recent_trend?.length > 1
              ? <TrendAreaChart data={insights.recent_trend} />
              : <p className="text-xs text-white/25 text-center py-10">
                  Not enough data for a trend chart yet.
                </p>
            }
          </div>

          {/* Top reviews */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              { label: 'Top Positive', key: 'top_positive', badge: 'positive' },
              { label: 'Top Negative', key: 'top_negative', badge: 'negative' },
            ].map(({ label, key, badge }) => (
              <div key={key} className="card">
                <h3 className="font-display font-semibold text-sm text-white/70 mb-3">{label}</h3>
                {insights?.[key]?.length > 0 ? (
                  <ul className="space-y-2">
                    {insights[key].map(r => (
                      <li key={r.review_id}
                        className="p-2.5 rounded-lg bg-surface-2/60 border border-[var(--border)] space-y-1">
                        <div className="flex items-center gap-2">
                          <SentimentBadge sentiment={badge} />
                          <span className="text-[10px] text-white/30 font-display font-semibold capitalize ml-auto">
                            {r.product}
                          </span>
                        </div>
                        <p className="text-xs text-white/55 line-clamp-2 font-body">{r.text}</p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-white/25 text-center py-6">No reviews yet</p>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
