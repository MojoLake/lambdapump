interface AIExplanationPanelProps {
  explanation: string | null | undefined;
}

export function AIExplanationPanel({ explanation }: AIExplanationPanelProps) {
  return (
    <div className="bg-slate-900/50 rounded-lg border border-white/10 p-6 h-[200px] flex flex-col">
      <h2 className="text-slate-200 mb-4 flex-shrink-0">AI Validation and Explanation</h2>
      <div className="text-slate-300 text-sm leading-relaxed overflow-y-auto flex-1">
        {explanation ? (
          <p>{explanation}</p>
        ) : (
          <p className="text-slate-500 italic">No explanation available for this timestep.</p>
        )}
      </div>
    </div>
  );
}
