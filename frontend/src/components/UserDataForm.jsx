import React from 'react';

const FIELDS = [
  { key: 'age',              label: 'Age',             type: 'number', min: 18, max: 100, placeholder: '18–100', unit: 'yrs' },
  { key: 'browsing_time',    label: 'Browsing Time',   type: 'number', min: 0,  max: 300, placeholder: 'minutes', unit: 'min' },
  { key: 'purchase_count',   label: 'Purchase Count',  type: 'number', min: 0,  max: 1000, placeholder: '# orders', unit: '#' },
  { key: 'purchase_history', label: 'Purchase History',type: 'number', min: 0,  max: 999999, placeholder: 'total spend (₹/$)', unit: '$' },
];

const DEVICE_OPTIONS = ['desktop', 'mobile', 'tablet'];
const LOCATION_OPTIONS = ['metro', 'urban', 'suburb', 'rural'];

export default function UserDataForm({ userData, onChange }) {
  const handleChange = (key, value) => {
    onChange({ ...userData, [key]: value });
  };

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold text-white mb-4">User Input Data</h2>

      {/* Numeric fields */}
      <div className="grid grid-cols-2 gap-3">
        {FIELDS.map(({ key, label, type, min, max, placeholder, unit }) => (
          <div key={key}>
            <label className="block text-xs font-medium text-white/50 mb-1.5">{label}</label>
            <div className="relative">
              <input
                type={type}
                min={min}
                max={max}
                value={userData[key] ?? ''}
                onChange={e => handleChange(key, type === 'number' ? parseFloat(e.target.value) || 0 : e.target.value)}
                placeholder={placeholder}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm
                  placeholder-white/25 focus:outline-none focus:border-blue-400/50 focus:bg-white/8 transition-all pr-10"
              />
              <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-white/30">{unit}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Device type */}
      <div>
        <label className="block text-xs font-medium text-white/50 mb-1.5">Device Type</label>
        <div className="flex gap-2">
          {DEVICE_OPTIONS.map(d => (
            <button
              key={d}
              onClick={() => handleChange('device_type', d)}
              className={`flex-1 py-2 rounded-lg text-xs font-medium border transition-all
                ${userData.device_type === d
                  ? 'border-blue-400/60 bg-blue-400/15 text-blue-300'
                  : 'border-white/10 bg-white/3 text-white/40 hover:text-white/70 hover:border-white/20'
                }`}
            >
              {d.charAt(0).toUpperCase() + d.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Location */}
      <div>
        <label className="block text-xs font-medium text-white/50 mb-1.5">Location</label>
        <div className="grid grid-cols-2 gap-2">
          {LOCATION_OPTIONS.map(loc => (
            <button
              key={loc}
              onClick={() => handleChange('location', loc)}
              className={`py-2 rounded-lg text-xs font-medium border transition-all
                ${userData.location === loc
                  ? 'border-emerald-400/60 bg-emerald-400/15 text-emerald-300'
                  : 'border-white/10 bg-white/3 text-white/40 hover:text-white/70 hover:border-white/20'
                }`}
            >
              {loc.charAt(0).toUpperCase() + loc.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Preview */}
      <div className="bg-white/3 rounded-lg p-3 border border-white/8">
        <p className="text-xs text-white/40 mb-2 font-mono">Request Preview</p>
        <pre className="text-xs text-emerald-400/80 font-mono overflow-auto max-h-32">
          {JSON.stringify(userData, null, 2)}
        </pre>
      </div>
    </div>
  );
}
