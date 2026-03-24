import { useState } from 'react'
import { toast } from 'react-hot-toast'
import { Send, Wand2, Star, ChevronDown } from 'lucide-react'
import { reviewsService, analysisService } from '../services/reviewService'
import SentimentResultCard from '../components/SentimentResultCard'
import { Spinner } from '../components/ui/UIComponents'

const LANGUAGES = [
  { code: 'auto', label: 'Auto-detect' },
  { code: 'en',   label: 'English'    },
  { code: 'fr',   label: 'French'     },
  { code: 'de',   label: 'German'     },
  { code: 'es',   label: 'Spanish'    },
  { code: 'it',   label: 'Italian'    },
  { code: 'pt',   label: 'Portuguese' },
  { code: 'nl',   label: 'Dutch'      },
  { code: 'ja',   label: 'Japanese'   },
  { code: 'zh',   label: 'Chinese'    },
  { code: 'ar',   label: 'Arabic'     },
  { code: 'hi',   label: 'Hindi'      },
]

const SAMPLE_REVIEWS = [
  "The product quality is outstanding! Arrived quickly and packaging was excellent. Would definitely buy again.",
  "Absolute waste of money. Broke after two days and customer service refused to help.",
  "Yeah, sure, 'premium quality' — if that's what they're calling garbage these days. Amazing!",
  "Delivery was fast but the item looks different from the photos. Quality is mediocre at best.",
]

export default function SubmitPage() {
  const [text,       setText]      = useState('')
  const [product,    setProduct]   = useState('')
  const [language,   setLanguage]  = useState('auto')
  const [rating,     setRating]    = useState(0)
  const [hoverRating,setHover]     = useState(0)
  const [mode,       setMode]      = useState('save')   // 'save' | 'quick'
  const [loading,    setLoading]   = useState(false)
  const [result,     setResult]    = useState(null)
  const charCount = text.length

  /* ── Submit ──────────────────────────────────────────── */
  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!text.trim() || text.trim().length < 5) {
      toast.error('Review must be at least 5 characters.')
      return
    }
    if (mode === 'save' && !product.trim()) {
      toast.error('Product name is required when saving.')
      return
    }

    setLoading(true)
    setResult(null)
    try {
      if (mode === 'save') {
        const data = await reviewsService.addReview({
          text,
          product,
          language: language === 'auto' ? undefined : language,
          rating:   rating || undefined,
        })
        setResult(data.analysis)
        toast.success('Review saved & analysed!')
      } else {
        const data = await analysisService.analyze(
          text,
          language === 'auto' ? undefined : language
        )
        setResult(data)
        toast.success('Analysis complete.')
      }
    } catch (err) {
      toast.error(err.displayMessage || 'Analysis failed.')
    } finally {
      setLoading(false)
    }
  }

  const loadSample = () => {
    const s = SAMPLE_REVIEWS[Math.floor(Math.random() * SAMPLE_REVIEWS.length)]
    setText(s)
    toast('Sample loaded', { icon: '📝' })
  }

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 page-enter">

      <div className="mb-8">
        <h1 className="font-display font-bold text-2xl text-white mb-1">Analyze Review</h1>
        <p className="text-sm text-white/40 font-body">
          Submit customer feedback for instant AI-powered sentiment analysis.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">

        {/* Mode toggle */}
        <div className="flex gap-2">
          {['save', 'quick'].map(m => (
            <button
              key={m} type="button"
              onClick={() => setMode(m)}
              className={`px-4 py-2 rounded-lg text-sm font-display font-semibold
                          transition-all duration-150 border
                          ${mode === m
                            ? 'bg-[rgba(0,229,255,0.08)] text-accent-cyan border-[rgba(0,229,255,0.2)]'
                            : 'border-[var(--border)] text-white/40 hover:text-white/60'
                          }`}
            >
              {m === 'save' ? '💾 Save Review' : '⚡ Quick Analyze'}
            </button>
          ))}
        </div>

        {/* Product + Language row (only in save mode) */}
        {mode === 'save' && (
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-white/40 mb-1.5 font-body uppercase tracking-wide">
                Product *
              </label>
              <input
                type="text"
                className="input-field"
                placeholder="e.g. AirPods Pro"
                value={product}
                onChange={e => setProduct(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-xs text-white/40 mb-1.5 font-body uppercase tracking-wide">
                Language
              </label>
              <div className="relative">
                <select
                  className="input-field appearance-none pr-8"
                  value={language}
                  onChange={e => setLanguage(e.target.value)}
                >
                  {LANGUAGES.map(l => (
                    <option key={l.code} value={l.code}>{l.label}</option>
                  ))}
                </select>
                <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4
                                        text-white/30 pointer-events-none" />
              </div>
            </div>
          </div>
        )}

        {/* Language selector alone in quick mode */}
        {mode === 'quick' && (
          <div className="max-w-xs">
            <label className="block text-xs text-white/40 mb-1.5 font-body uppercase tracking-wide">
              Language
            </label>
            <div className="relative">
              <select
                className="input-field appearance-none pr-8"
                value={language}
                onChange={e => setLanguage(e.target.value)}
              >
                {LANGUAGES.map(l => (
                  <option key={l.code} value={l.code}>{l.label}</option>
                ))}
              </select>
              <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4
                                      text-white/30 pointer-events-none" />
            </div>
          </div>
        )}

        {/* Rating (save mode) */}
        {mode === 'save' && (
          <div>
            <label className="block text-xs text-white/40 mb-1.5 font-body uppercase tracking-wide">
              Rating (optional)
            </label>
            <div className="flex gap-1">
              {[1, 2, 3, 4, 5].map(n => (
                <button
                  key={n} type="button"
                  onMouseEnter={() => setHover(n)}
                  onMouseLeave={() => setHover(0)}
                  onClick={() => setRating(r => r === n ? 0 : n)}
                  className="transition-transform hover:scale-110"
                >
                  <Star
                    className="w-5 h-5"
                    fill={(hoverRating || rating) >= n ? '#f59e0b' : 'transparent'}
                    stroke={(hoverRating || rating) >= n ? '#f59e0b' : 'rgba(255,255,255,0.2)'}
                  />
                </button>
              ))}
              {rating > 0 && (
                <span className="text-xs text-white/30 self-center ml-2">
                  {rating}/5
                </span>
              )}
            </div>
          </div>
        )}

        {/* Review textarea */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-xs text-white/40 font-body uppercase tracking-wide">
              Review Text *
            </label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={loadSample}
                className="text-[10px] text-white/30 hover:text-accent-cyan transition-colors
                           flex items-center gap-1"
              >
                <Wand2 className="w-3 h-3" /> Load sample
              </button>
              <span className={`text-[10px] font-mono ${charCount > 4800 ? 'text-rose-400' : 'text-white/25'}`}>
                {charCount}/5000
              </span>
            </div>
          </div>
          <textarea
            className="input-field resize-none"
            rows={6}
            placeholder="Paste or type a customer review here…"
            value={text}
            onChange={e => setText(e.target.value)}
            maxLength={5000}
            required
          />
        </div>

        {/* Submit */}
        <button
          type="submit"
          disabled={loading || !text.trim()}
          className="btn-primary w-full flex items-center justify-center gap-2 py-3"
        >
          {loading
            ? <><Spinner size="sm" /> Analysing…</>
            : <><Send className="w-4 h-4" /> {mode === 'save' ? 'Save & Analyse' : 'Analyse Now'}</>
          }
        </button>
      </form>

      {/* Result */}
      {result && (
        <div className="mt-8">
          <h2 className="font-display font-semibold text-sm text-white/50 uppercase
                         tracking-wider mb-3">
            Analysis Result
          </h2>
          <SentimentResultCard data={result} />
        </div>
      )}
    </div>
  )
}
