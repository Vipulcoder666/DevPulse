import { useMemo } from 'react';

const LEVEL_COLORS = [
  'bg-[#161d26]',
  'bg-[#0e4429]',
  'bg-[#006d32]',
  'bg-[#26a641]',
  'bg-[#39d353]',
];

export default function ContributionHeatmap({ days = [] }) {
  const weeks = useMemo(() => {
    if (!days.length) return [];
    const grouped = [];
    let currentWeek = [];
    days.forEach((day, idx) => {
      const weekday = new Date(`${day.date}T00:00:00Z`).getUTCDay();
      if (idx === 0 && weekday > 0) {
        for (let i = 0; i < weekday; i += 1) {
          currentWeek.push(null);
        }
      }
      currentWeek.push(day);
      if (currentWeek.length === 7) {
        grouped.push(currentWeek);
        currentWeek = [];
      }
    });
    if (currentWeek.length > 0) {
      while (currentWeek.length < 7) currentWeek.push(null);
      grouped.push(currentWeek);
    }
    return grouped;
  }, [days]);

  if (!days.length) {
    return (
      <div className="h-32 flex items-center justify-center text-sm text-inkMuted">
        No contribution calendar data synced yet.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto pb-2">
      <div className="inline-flex gap-1 min-w-max">
        {weeks.map((week, wIdx) => (
          <div key={wIdx} className="flex flex-col gap-1">
            {week.map((day, dIdx) => {
              if (!day) {
                return <div key={dIdx} className="w-3 h-3 rounded-sm bg-transparent" />;
              }
              const count = day.count || 0;
              const level =
                day.level !== undefined
                  ? Math.min(4, Math.max(0, day.level))
                  : count === 0
                    ? 0
                    : count <= 2
                      ? 1
                      : count <= 5
                        ? 2
                        : count <= 10
                          ? 3
                          : 4;
              return (
                <div
                  key={day.date}
                  title={`${day.date}: ${count} contribution${count === 1 ? '' : 's'}`}
                  className={`w-3 h-3 rounded-sm ${LEVEL_COLORS[level]} hover:ring-1 hover:ring-ink/50 transition-shadow`}
                />
              );
            })}
          </div>
        ))}
      </div>
      <div className="flex items-center justify-end gap-1.5 mt-3 text-[11px] text-inkMuted">
        <span>Less</span>
        {LEVEL_COLORS.map((cls, i) => (
          <span key={i} className={`w-3 h-3 rounded-sm ${cls}`} />
        ))}
        <span>More</span>
      </div>
    </div>
  );
}
