import { createTheme } from '@mui/material/styles'

export default createTheme({
  palette: {
    primary: { main: '#245343', dark: '#173c30', contrastText: '#fff' },
    secondary: { main: '#9b552e' },
    background: { default: '#f7f6f1', paper: '#fffefa' },
    text: { primary: '#192a23', secondary: '#526259' },
    divider: '#dce2d9',
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif',
    button: { textTransform: 'none', fontWeight: 700 },
  },
  components: {
    MuiButton: { defaultProps: { disableElevation: true } },
    MuiTextField: { defaultProps: { size: 'small' } },
  },
})
