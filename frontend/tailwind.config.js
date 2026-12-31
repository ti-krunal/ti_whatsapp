import frappeUIPreset from 'frappe-ui/tailwind'

export default {
  presets: [frappeUIPreset],
  content: ['./index.html', './src/**/*.{vue,js}'],
  theme: {
    extend: {
      colors: {
        wa: {
          accent: '#00a884',
          'accent-dark': '#008069',
          panel: '#f0f2f5',
          chat: '#efeae2',
          out: '#d9fdd3',
          border: '#e9edef',
          muted: '#667781',
          text: '#111b21',
          tick: '#53bdeb',
        },
      },
    },
  },
  plugins: [],
}
