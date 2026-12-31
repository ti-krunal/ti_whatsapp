import { io } from 'socket.io-client'

let socket

// Same connection rules as Frappe CRM: on a port (bench start) the socket
// server listens on socketio_port; behind nginx it shares the site's host.
export function initSocket() {
  const socketio_port = window.socketio_port || 9000
  const host = window.location.hostname
  const siteName = window.site_name
  const port = window.location.port ? `:${socketio_port}` : ''
  const protocol = port ? 'http' : 'https'
  const url = `${protocol}://${host}${port}/${siteName}`

  socket = io(url, {
    withCredentials: true,
    reconnectionDelay: 2000,
    reconnectionDelayMax: 30000,
    randomizationFactor: 0.5,
  })
  return socket
}

export function useSocket() {
  return socket
}
