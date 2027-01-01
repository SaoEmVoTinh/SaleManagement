import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const rootDir = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const backendDir = resolve(rootDir, 'backend')
const frontendDir = resolve(rootDir, 'frontend')

const isWindows = process.platform === 'win32'
const onlyBackend = process.argv.includes('--be')

function resolvePythonExecutable() {
  if (process.env.PYTHON) return process.env.PYTHON

  const venvUvicorn = isWindows
    ? resolve(rootDir, '.venv', 'Scripts', 'uvicorn.exe')
    : resolve(rootDir, '.venv', 'bin', 'uvicorn')
  const venvPython = isWindows
    ? resolve(rootDir, '.venv', 'Scripts', 'python.exe')
    : resolve(rootDir, '.venv', 'bin', 'python')

  if (existsSync(venvUvicorn) && existsSync(venvPython)) {
    return venvPython
  }
  return 'python'
}

const COLORS = {
  BE: '\x1b[36m', // cyan
  FE: '\x1b[32m', // green
  RESET: '\x1b[0m',
}

const children = []
let shuttingDown = false

function pipeWithPrefix(stream, label, target) {
  let buffer = ''
  const prefix = `${COLORS[label]}[${label}]${COLORS.RESET} `
  stream.setEncoding('utf8')
  stream.on('data', (chunk) => {
    buffer += chunk
    const lines = buffer.split(/\r?\n/)
    buffer = lines.pop() ?? ''
    for (const line of lines) {
      target.write(`${prefix}${line}\n`)
    }
  })
  stream.on('end', () => {
    if (buffer.length > 0) {
      target.write(`${prefix}${buffer}\n`)
      buffer = ''
    }
  })
}

function killProcessTree(child) {
  if (!child || child.exitCode !== null || child.killed) return
  if (isWindows) {
    spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], {
      stdio: 'ignore',
    })
  } else {
    child.kill('SIGTERM')
  }
}

function shutdown(exitCode = 0) {
  if (shuttingDown) return
  shuttingDown = true
  for (const child of children) {
    killProcessTree(child)
  }
  setTimeout(() => process.exit(exitCode), 300)
}

function startService(label, command, args, cwd) {
  const child = spawn(command, args, {
    cwd,
    env: { ...process.env, FORCE_COLOR: '1' },
    shell: isWindows && command === 'npm',
    stdio: ['inherit', 'pipe', 'pipe'],
  })

  children.push(child)
  pipeWithPrefix(child.stdout, label, process.stdout)
  pipeWithPrefix(child.stderr, label, process.stderr)

  child.on('error', (err) => {
    process.stderr.write(`${COLORS[label]}[${label}]${COLORS.RESET} Failed to start: ${err.message}\n`)
    shutdown(1)
  })

  child.on('exit', (code) => {
    if (!shuttingDown) {
      process.stderr.write(
        `${COLORS[label]}[${label}]${COLORS.RESET} Process exited with code ${code ?? 0}. Stopping all services...\n`,
      )
      shutdown(code ?? 0)
    }
  })

  return child
}

process.on('SIGINT', () => shutdown(0))
process.on('SIGTERM', () => shutdown(0))

const pythonExe = resolvePythonExecutable()
startService(
  'BE',
  pythonExe,
  ['-m', 'uvicorn', 'app.main:app', '--reload', '--port', '8000'],
  backendDir,
)

if (!onlyBackend) {
  startService('FE', 'npm', ['run', 'dev'], frontendDir)
}
