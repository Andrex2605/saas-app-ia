import type { PropsWithChildren, ReactNode } from 'react';
import { useAuth } from '@clerk/nextjs';

type PlanRolePermissionFeature =
  | { plan: string; role?: never; permission?: never; feature?: never }
  | { role: string; plan?: never; permission?: never; feature?: never }
  | { permission: string; plan?: never; role?: never; feature?: never }
  | { feature: string; plan?: never; role?: never; permission?: never };

type ProtectProps = PropsWithChildren<
  {
    fallback?: ReactNode;
    when?: 'signed-in' | 'signed-out';
  } & Partial<PlanRolePermissionFeature>
>;

/**
 * Compat wrapper for older <Protect> examples.
 * Clerk Core 3 replaced <Protect> with <Show>; this keeps your JSX stable.
 */
export function Protect(props: ProtectProps) {
  const { fallback = null, children, when, ...rest } = props;
  const { isSignedIn, has } = useAuth();

  if (when === 'signed-out') return isSignedIn ? <>{fallback}</> : <>{children}</>;
  if (when === 'signed-in') return isSignedIn ? <>{children}</> : <>{fallback}</>;

  // Default: require signed-in
  if (!isSignedIn) return <>{fallback}</>;

  const checks = rest as Partial<Record<'plan' | 'role' | 'permission' | 'feature', string>>;
  const entries = Object.entries(checks).filter(([, v]) => typeof v === 'string' && v.length);

  // If no authorization criteria provided, treat as signed-in gate
  if (entries.length === 0) return <>{children}</>;

  const [key, value] = entries[0] as [
    'plan' | 'role' | 'permission' | 'feature',
    string,
  ];

  const allowed = has({ [key]: value } as any);
  return allowed ? <>{children}</> : <>{fallback}</>;
}

