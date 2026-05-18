'use client';

import { useState } from 'react';
import { useDocumentStore } from '../hooks/useDocumentStore';
import { FiZap, FiArrowRight, FiLoader } from 'react-icons/fi';
import toast from 'react-hot-toast';

const SUGGESTIONS = [
  "Simplify this text",
  "Translate to English",
  "Fix OCR errors",
  "Remove this paragraph"
];

export default function AiActionPanel() {
  const { selectedElementIds, executeAiCommand, health } = useDocumentStore();
  const [command, setCommand] = useState('');
  const [isExecuting, setIsExecuting] = useState(false);

  if (selectedElementIds.length === 0) return null;

  const handleSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!command.trim()) return;

    if (!health?.gemini_available) {
      toast.error('AI provider not configured. Add Gemini API key to .env for AI actions.');
      return;
    }

    setIsExecuting(true);
    const toastId = toast.loading('Executing AI command...');
    try {
      await executeAiCommand(command);
      toast.success('Command executed', { id: toastId });
      setCommand('');
    } catch (e) {
      toast.error('Command failed', { id: toastId });
    } finally {
      setIsExecuting(false);
    }
  };

  const handleSuggestionClick = (cmd: string) => {
    setCommand(cmd);
    // Don't auto-submit, let user review
  };

  return (
    <div className="p-4 bg-docos-primary/5">
      <div className="flex items-center mb-3">
        <FiZap className="text-docos-primary mr-2" />
        <h3 className="font-medium text-sm">AI Layer Actions</h3>
      </div>
      
      <form onSubmit={handleSubmit} className="relative">
        <input
          type="text"
          value={command}
          onChange={(e) => setCommand(e.target.value)}
          placeholder="e.g. Translate to Spanish..."
          disabled={isExecuting}
          className="w-full bg-docos-bg border border-docos-border rounded-lg pl-3 pr-10 py-2 text-sm focus:outline-none focus:border-docos-primary transition-colors disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={!command.trim() || isExecuting}
          className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-docos-text-dim hover:text-docos-primary disabled:opacity-50 transition-colors"
        >
          {isExecuting ? <FiLoader className="animate-spin" /> : <FiArrowRight />}
        </button>
      </form>

      <div className="flex flex-wrap gap-2 mt-3">
        {SUGGESTIONS.map((sug, i) => (
          <button
            key={i}
            onClick={() => handleSuggestionClick(sug)}
            className="text-[10px] bg-docos-surface hover:bg-docos-primary/20 border border-docos-border hover:border-docos-primary/50 rounded-full px-2 py-1 transition-colors"
          >
            {sug}
          </button>
        ))}
      </div>
    </div>
  );
}
