// Cómo se ve cada estado de una materia: el nombre, el ícono y los colores (claro y oscuro).
// Los estados son los que calcula grafo.py en el backend. Lo usan el mapa, la lista, el panel y el Inicio.

import { CheckCircle2, BadgeCheck, Clock, Circle, Lock } from 'lucide-react'

export const ESTADO_CONFIG = {
  aprobada: {
    label: 'Aprobada',
    icon: CheckCircle2,
    border: 'border-[#0ca30c] dark:border-[#4ade80]/60',
    bg: 'bg-[#0ca30c]/10 dark:bg-[#4ade80]/10',
    text: 'text-[#0ca30c] dark:text-[#4ade80]',
  },
  regular: {
    label: 'Regular',
    icon: BadgeCheck,
    border: 'border-[#2a78d6] dark:border-[#60a5fa]/60',
    bg: 'bg-[#2a78d6]/10 dark:bg-[#60a5fa]/10',
    text: 'text-[#2a78d6] dark:text-[#60a5fa]',
  },
  cursando: {
    label: 'Cursando',
    icon: Clock,
    border: 'border-[#c98500] dark:border-[#fbbf24]/60',
    bg: 'bg-[#fab219]/15 dark:bg-[#fbbf24]/10',
    text: 'text-[#946200] dark:text-[#fbbf24]',
  },
  disponible: {
    label: 'Disponible',
    icon: Circle,
    border: 'border-slate-400 dark:border-slate-600',
    bg: 'bg-white dark:bg-slate-900',
    text: 'text-slate-600 dark:text-slate-300',
  },
  bloqueada: {
    label: 'Bloqueada',
    icon: Lock,
    border: 'border-slate-200 dark:border-slate-800',
    bg: 'bg-slate-50 dark:bg-slate-900/40',
    text: 'text-slate-400 dark:text-slate-500',
  },
}

// Si llega un estado que no conocemos, la mostramos como bloqueada.
export function configDeEstado(estado) {
  return ESTADO_CONFIG[estado] ?? ESTADO_CONFIG.bloqueada
}
