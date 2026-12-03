import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, Leaf, AlertCircle, Loader2 } from 'lucide-react'
import { chatApi } from '../utils/api'
import { useAppStore } from '../store/appStore'
import type { ChatMessage } from '../types'
import toast from 'react-hot-toast'
import { Link } from 'react-router-dom'

const SUGGESTIONS = [
  'How much protein is in paneer?',
  'Is ragi healthy?',
  'Suggest a high-protein vegetarian breakfast',
  'How can I improve my fibre intake?',
  'What should I eat after a workout?',
  'Create a vegetarian meal plan for me',
]

function TypingIndicator() {
  return (
    <div className="flex items-end gap-2.5 message-enter">
      <div className="w-8 h-8 rounded-full bg-teal-100 flex items-center justify-center flex-shrink-0">
        <Bot size={15} className="text-teal-600" />
      </div>
      <div className="bg-white border border-gray-100 rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
        <div className="flex gap-1.5 items-center h-4">
          <div className="typing-dot w-2 h-2 bg-gray-400 rounded-full" />
          <div className="typing-dot w-2 h-2 bg-gray-400 rounded-full" />
          <div className="typing-dot w-2 h-2 bg-gray-400 rounded-full" />
        </div>
      </div>
    </div>
  )
}

function MessageBubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex items-end gap-2.5 message-enter ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${isUser ? 'bg-teal-600' : 'bg-teal-100'}`}>
        {isUser ? <User size={15} className="text-white" /> : <Bot size={15} className="text-teal-600" />}
      </div>
      <div className={`max-w-[80%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed ${
          isUser
            ? 'bg-teal-600 text-white rounded-br-sm'
            : 'bg-white border border-gray-100 text-gray-800 rounded-bl-sm shadow-sm'
        }`}>
          <div className="whitespace-pre-wrap">{msg.content}</div>
        </div>
        {msg.sources && msg.sources.length > 0 && (
          <div className="flex flex-wrap gap-1 px-1">
            {msg.sources.map(s => (
              <span key={s} className="text-xs bg-gray-100 text-gray-500 rounded-full px-2 py-0.5">📚 {s}</span>
            ))}
          </div>
        )}
        {msg.agent_used && (
          <span className="text-xs text-gray-400 px-1">via {msg.agent_used.replace('_', ' ')} agent</span>
        )}
      </div>
    </div>
  )
}

export default function ChatPage() {
  const { userId, userProfile } = useAppStore()
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content: `Hello${userProfile?.name ? `, ${userProfile.name.split(' ')[0]}` : ''}! 👋 I'm NutriMind AI, your personal nutrition assistant.\n\nI can help you with:\n• Nutritional information about Indian foods\n• Personalized meal plans\n• Food logging and analysis\n• General dietary guidance\n\nWhat would you like to know today?`,
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [convId, setConvId] = useState<string | undefined>()
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const sendMessage = async (text?: string) => {
    const msg = text || input.trim()
    if (!msg || loading) return

    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: msg }])
    setLoading(true)

    try {
      const res = await chatApi.send({
        user_id: userId || 'anonymous',
        message: msg,
        conversation_id: convId,
      })
      const { message, sources, agent_used, conversation_id, is_demo } = res.data
      setConvId(conversation_id)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: is_demo ? message : message,
        sources,
        agent_used,
      }])
      if (is_demo) {
        toast('Running in demo mode — configure IBM_WATSONX_API_KEY for real AI responses', {
          icon: '⚠️',
          duration: 5000,
        })
      }
    } catch (err: any) {
      toast.error('Failed to send message')
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
      }])
    } finally {
      setLoading(false)
    }
  }

  if (!userId) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4 text-center px-4">
        <Bot size={48} className="text-teal-600 opacity-50" />
        <h2 className="text-xl font-semibold text-gray-700">Create a profile to personalize your experience</h2>
        <p className="text-gray-500 text-sm">Chat works without a profile, but responses are more accurate with one</p>
        <div className="flex gap-3">
          <Link to="/onboarding" className="btn-primary">Create Profile</Link>
          <button onClick={() => useAppStore.setState({ userId: 'anonymous' })} className="btn-secondary text-sm">Continue without profile</button>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-6 h-[calc(100vh-5rem)] flex flex-col">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">AI Nutrition Chat</h1>
        <p className="text-sm text-gray-500 mt-1">Powered by IBM Granite via watsonx.ai</p>
      </div>

      {/* Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 mb-4 flex gap-2 text-xs text-amber-800 flex-shrink-0">
        <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
        Educational guidance only. Not medical advice. Consult a healthcare professional for medical decisions.
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-1">
        {messages.map((msg, i) => <MessageBubble key={i} msg={msg} />)}
        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length < 3 && (
        <div className="flex gap-2 overflow-x-auto pb-2 mb-3 flex-shrink-0">
          {SUGGESTIONS.slice(0, 4).map(s => (
            <button key={s} onClick={() => sendMessage(s)}
              className="flex-shrink-0 text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-full px-3 py-1.5 transition-colors">
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="flex gap-2 flex-shrink-0">
        <input
          className="input flex-1"
          placeholder="Ask about nutrition, foods, meal plans…"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
          disabled={loading}
        />
        <button onClick={() => sendMessage()} disabled={!input.trim() || loading}
          className="btn-primary px-4 disabled:opacity-50">
          {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
        </button>
      </div>
    </div>
  )
}
