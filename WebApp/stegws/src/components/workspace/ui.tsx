import type { ButtonHTMLAttributes, ReactNode } from "react";

const variants = {
  primary: "bg-brass text-ink hover:brightness-110",
  quiet: "border border-line bg-raised text-fg hover:border-brass",
  ghost: "bg-transparent text-fg hover:bg-raised",
  danger: "bg-transparent text-bad hover:bg-raised",
} as const;

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof variants }) {
  return (
    <button
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-40 ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function Field({
  label,
  children,
}: {
  label?: string;
  children: ReactNode;
}) {
  return (
    <label className="block">
      {label ? <span className="mb-1.5 block text-sm text-muted">{label}</span> : null}
      {children}
    </label>
  );
}

export const controlClass =
  "min-h-11 w-full rounded-xl border border-line bg-field px-3 text-base text-fg outline-none placeholder:text-faint focus:border-brass";

export function Panel({
  title,
  footer,
  children,
}: {
  title?: string;
  footer?: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-2xl border border-line bg-surface px-4 py-4">
      {title ? <h2 className="mb-3 font-serif text-lg font-medium text-fg">{title}</h2> : null}
      <div className="flex flex-col gap-3">{children}</div>
      {footer ? <p className="mt-3 text-sm leading-relaxed text-muted">{footer}</p> : null}
    </section>
  );
}

export function Note({ children }: { children: ReactNode }) {
  return <p className="text-sm leading-relaxed text-warn">{children}</p>;
}

export function Muted({ children }: { children: ReactNode }) {
  return <p className="text-sm leading-relaxed text-muted">{children}</p>;
}

export function EmptyMark({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-2 px-6 py-16 text-center">
      <p className="font-serif text-2xl text-fg">{title}</p>
      <p className="max-w-xs text-sm text-muted">{detail}</p>
    </div>
  );
}
