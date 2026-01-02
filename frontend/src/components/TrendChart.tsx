import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceLine } from 'recharts';

interface TrendChartProps {
  data: Array<{
    date: string;
    value: number | null;
    reference_min?: number | null;
    reference_max?: number | null;
  }>;
  testName: string;
  unit?: string;
}

export default function TrendChart({ data, testName, unit }: TrendChartProps) {
  // Format data for recharts
  const chartData = data.map(point => ({
    date: new Date(point.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    value: point.value,
    refMin: point.reference_min,
    refMax: point.reference_max,
  }));

  // Get reference range from first data point
  const refMin = data[0]?.reference_min;
  const refMax = data[0]?.reference_max;

  return (
    <div style={{ width: '100%', height: 300 }}>
      <ResponsiveContainer>
        <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="date" />
          <YAxis 
            label={{ value: unit || '', angle: -90, position: 'insideLeft' }}
          />
          <Tooltip 
            formatter={(value: any) => [
              `${value} ${unit || ''}`,
              testName
            ]}
          />
          <Legend />
          
          {refMin && (
            <ReferenceLine 
              y={refMin} 
              stroke="#27ae60" 
              strokeDasharray="3 3"
              label="Min"
            />
          )}
          
          {refMax && (
            <ReferenceLine 
              y={refMax} 
              stroke="#27ae60" 
              strokeDasharray="3 3"
              label="Max"
            />
          )}
          
          <Line 
            type="monotone" 
            dataKey="value" 
            stroke="#3498db" 
            strokeWidth={2}
            dot={{ fill: '#3498db', r: 4 }}
            name={testName}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

