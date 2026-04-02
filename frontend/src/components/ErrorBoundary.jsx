import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="loading-screen error-screen" role="alert">
          <div className="loading-radar" />
          <div className="loading-text">The radar display failed to render.</div>
          <button
            className="ctrl-btn danger"
            onClick={() => window.location.reload()}
            type="button"
          >
            Reload App
          </button>
        </div>
      )
    }

    return this.props.children
  }
}