import type { ReactNode } from 'react';

export function Empty({ title, children, actions }: { title: string; children?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="empty">
      <h2>{title}</h2>
      {children && <p className="muted">{children}</p>}
      {actions && <div className="row center">{actions}</div>}
    </div>
  );
}

export const Failed = ({ message, retry }: { message?: string; retry: () => void }) => (
  <Empty title="That did not load" actions={<button type="button" className="btn" onClick={retry}>Try again</button>}>
    {message ?? 'Something went wrong on our side.'}
  </Empty>
);
