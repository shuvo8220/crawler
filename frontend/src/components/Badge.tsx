import styles from './Badge.module.scss'

type Variant = 'default' | 'success' | 'error' | 'warning' | 'info' | 'running'

interface Props {
  label: string
  variant?: Variant
  dot?: boolean
}

export default function Badge({ label, variant = 'default', dot = false }: Props) {
  return (
    <span className={`${styles.badge} ${styles[variant]}`}>
      {dot && <span className={styles.dot} />}
      {label}
    </span>
  )
}
