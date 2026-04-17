import { useState, useEffect } from 'react'

interface Settings {
  llm_provider: string
  llm_api_key: string
  llm_model: string
}

interface SettingsDialogProps {
  isOpen: boolean
  onClose: () => void
  onSave: (settings: Settings) => Promise<void>
  initialSettings?: Settings | null
}

const PROVIDERS = [
  { value: 'openai', label: 'OpenAI', defaultModel: 'gpt-4o' },
  { value: 'anthropic', label: 'Anthropic', defaultModel: 'claude-3-opus-20240229' },
  { value: 'deepseek', label: 'DeepSeek', defaultModel: 'deepseek-chat' },
  { value: 'dashscope', label: '阿里云百炼 (DashScope)', defaultModel: 'glm-5' },
  { value: 'ollama', label: 'Ollama (Local)', defaultModel: 'llama2' },
]

export default function SettingsDialog({ isOpen, onClose, onSave, initialSettings }: SettingsDialogProps) {
  const [settings, setSettings] = useState<Settings>({
    llm_provider: 'openai',
    llm_api_key: '',
    llm_model: 'gpt-4o',
  })
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  // Load initial settings when dialog opens
  useEffect(() => {
    if (isOpen && initialSettings) {
      setSettings({
        llm_provider: initialSettings.llm_provider || 'openai',
        llm_api_key: '', // Don't pre-fill API key for security
        llm_model: initialSettings.llm_model || 'gpt-4o',
      })
    }
  }, [isOpen, initialSettings])

  // Reset form when dialog closes
  useEffect(() => {
    if (!isOpen) {
      setError(null)
      setSuccess(null)
    }
  }, [isOpen])

  const handleProviderChange = (provider: string) => {
    const providerInfo = PROVIDERS.find(p => p.value === provider)
    setSettings(prev => ({
      ...prev,
      llm_provider: provider,
      llm_model: providerInfo?.defaultModel || prev.llm_model,
    }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    setError(null)
    setSuccess(null)

    // Validation
    if (!settings.llm_api_key.trim()) {
      setError('API Key is required')
      setIsLoading(false)
      return
    }

    if (!settings.llm_model.trim()) {
      setError('Model name is required')
      setIsLoading(false)
      return
    }

    try {
      await onSave(settings)
      setSuccess('Settings saved successfully!')
      setTimeout(() => {
        onClose()
      }, 1000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings')
    } finally {
      setIsLoading(false)
    }
  }

  const handleClose = () => {
    setError(null)
    setSuccess(null)
    onClose()
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-md max-h-[90vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 px-6 py-4">
          <h2 className="text-xl font-bold text-white">LLM Settings</h2>
          <p className="text-blue-100 text-sm">Configure your AI provider and credentials</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {/* Provider Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              LLM Provider
            </label>
            <select
              value={settings.llm_provider}
              onChange={(e) => handleProviderChange(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 
                focus:border-blue-500 outline-none transition-all"
            >
              {PROVIDERS.map(provider => (
                <option key={provider.value} value={provider.value}>
                  {provider.label}
                </option>
              ))}
            </select>
          </div>

          {/* API Key Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              API Key
              {initialSettings?.llm_api_key && (
                <span className="text-xs text-gray-500 ml-2">
                  (Current: {initialSettings.llm_api_key})
                </span>
              )}
            </label>
            <input
              type="password"
              value={settings.llm_api_key}
              onChange={(e) => setSettings(prev => ({ ...prev, llm_api_key: e.target.value }))}
              placeholder="Enter your API key"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 
                focus:border-blue-500 outline-none transition-all"
            />
            <p className="text-xs text-gray-500 mt-1">
              For OpenAI, Anthropic, and DashScope: key should start with &quot;sk-&quot;
            </p>
          </div>

          {/* Model Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Model Name
            </label>
            <input
              type="text"
              value={settings.llm_model}
              onChange={(e) => setSettings(prev => ({ ...prev, llm_model: e.target.value }))}
              placeholder="Enter model name"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 
                focus:border-blue-500 outline-none transition-all"
            />
            <p className="text-xs text-gray-500 mt-1">
              Examples: gpt-4o, claude-3-opus, glm-5, deepseek-chat
            </p>
          </div>

          {/* Error Message */}
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
              {error}
            </div>
          )}

          {/* Success Message */}
          {success && (
            <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-lg text-sm">
              {success}
            </div>
          )}

          {/* Buttons */}
          <div className="flex gap-3 pt-4">
            <button
              type="button"
              onClick={handleClose}
              disabled={isLoading}
              className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg 
                hover:bg-gray-50 transition-colors disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isLoading}
              className="flex-1 px-4 py-2 bg-gradient-to-r from-blue-600 to-purple-600 text-white 
                rounded-lg hover:opacity-90 transition-all disabled:opacity-50 font-medium"
            >
              {isLoading ? 'Saving...' : 'Save Settings'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}