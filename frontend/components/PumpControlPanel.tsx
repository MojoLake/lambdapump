interface Pump {
  id: string;
  label: string;
  active: boolean;
  power: number;
}

interface PumpControlPanelProps {
  pumps: Pump[];
}

export function PumpControlPanel({ pumps }: PumpControlPanelProps) {
  return (
    <div className="bg-slate-900/50 rounded-lg border border-white/10 p-6">
      <h2 className="text-slate-200 mb-4">Pump Control Panel</h2>
      <div className="grid grid-cols-2 gap-3">
        {pumps.map((pump) => (
          <div
            key={pump.id}
            className={`p-4 rounded-lg border-2 transition-all ${
              pump.active ? 'bg-green-950 border-green-600' : 'bg-slate-900 border-slate-600'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-300">{pump.label}</span>
              <div
                className={`size-3 rounded-full ${
                  pump.active ? 'bg-green-500 animate-pulse' : 'bg-slate-600'
                }`}
              />
            </div>
            <div className="space-y-1">
              <div className="flex justify-between">
                <span className="text-slate-500 text-sm">Power</span>
                <span className={pump.active ? 'text-green-400 text-sm' : 'text-slate-500 text-sm'}>
                  {pump.power.toFixed(1)} kW
                </span>
              </div>
              <div className="flex justify-between">
                {/* <span className="text-slate-500 text-sm">Status</span> */}
                {/* <span className={pump.active ? 'text-green-400 text-sm' : 'text-slate-500 text-sm'}> */}
                {/* {pump.active ? 'Active' : 'Standby'} */}
                {/* </span> */}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
