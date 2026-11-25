import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, readdirSync } from 'node:fs'
import { delimiter, dirname, resolve } from 'node:path'
import { networkInterfaces } from 'node:os'
import { fileURLToPath } from 'node:url'

function getLanAddress(): string {
  const interfaces = Object.entries(networkInterfaces())
  const wifiInterfaces = interfaces.filter(([name]) =>
    /wi-?fi|wlan|wireless/i.test(name),
  )
  const virtualAdapter = /virtual|wsl|hyper-v|docker|vmware|virtualbox|bluetooth|vpn|tailscale|zerotier/i
  const otherInterfaces = interfaces.filter(
    ([name]) =>
      !virtualAdapter.test(name) &&
      !wifiInterfaces.some(([wifiName]) => wifiName === name),
  )

  for (const [, addresses] of [...wifiInterfaces, ...otherInterfaces]) {
    const address = addresses?.find(
      (item) =>
        !item.internal &&
        item.family === 'IPv4' &&
        !item.address.startsWith('169.254.'),
    )
    if (address) return address.address
  }

  throw new Error(
    'No active Wi-Fi or LAN IPv4 address was found. Connect to Wi-Fi and restart Vite.',
  )
}

function findMkcertExecutable(): string {
  const executableName = process.platform === 'win32' ? 'mkcert.exe' : 'mkcert'
  const pathCandidates = (process.env.PATH ?? '')
    .split(delimiter)
    .filter(Boolean)
    .map((directory) => resolve(directory, executableName))
  const localAppData = process.env.LOCALAPPDATA
  const winGetLinks = localAppData
    ? resolve(localAppData, 'Microsoft', 'WinGet', 'Links', executableName)
    : undefined
  const winGetPackages = localAppData
    ? resolve(localAppData, 'Microsoft', 'WinGet', 'Packages')
    : undefined
  const packageDirectory =
    winGetPackages &&
    existsSync(winGetPackages) &&
    readdirSync(winGetPackages, { withFileTypes: true }).find(
      (entry) =>
        entry.isDirectory() && entry.name.startsWith('FiloSottile.mkcert_'),
    )
  const winGetPackageExecutable =
    winGetPackages && packageDirectory
      ? resolve(winGetPackages, packageDirectory.name, executableName)
      : undefined
  const candidates = [
    ...pathCandidates,
    winGetLinks,
    winGetPackageExecutable,
  ].filter((candidate): candidate is string => Boolean(candidate))
  const executable = candidates.find((candidate) => existsSync(candidate))

  if (!executable) {
    throw new Error(
      'mkcert was not found. Install it and ensure it is available in PATH or via WinGet.',
    )
  }

  return executable
}

export default defineConfig(({ command }) => {
  const host = command === 'serve' ? getLanAddress() : 'localhost'
  const certificateDirectory = resolve(
    dirname(fileURLToPath(import.meta.url)),
    'certs',
  )
  const certificatePath = resolve(certificateDirectory, 'lan.pem')
  const keyPath = resolve(certificateDirectory, 'lan-key.pem')

  if (command === 'serve') {
    mkdirSync(certificateDirectory, { recursive: true })
    execFileSync(
      findMkcertExecutable(),
      [
        '-cert-file',
        certificatePath,
        '-key-file',
        keyPath,
        host,
      ],
      { stdio: 'inherit' },
    )
  }

  return {
    plugins: [react()],
    server: {
      host,
      port: 5174,
      strictPort: true,
      ...(command === 'serve'
        ? {
            https: {
              cert: readFileSync(certificatePath),
              key: readFileSync(keyPath),
            },
          }
        : {}),
      proxy: {
        '/health': {
          target: 'http://localhost:8000',
          changeOrigin: true,
        },
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true,
        },
      },
    },
  }
})
