import { useEffect, useState } from "react";
import { fetchMe, type MeOut } from "../../api/auth";
import { ApiError, errorMessage } from "../../api/client";

export type StaffSession =
  | { kind: "loading" }
  | { kind: "signedIn"; me: MeOut }
  | { kind: "signedOut" }
  | { kind: "failed"; message: string };

/** 401: oturum yok ya da bitti; ön yüz girişe döner (ADR-016). */
export const isSignedOut = (error: unknown) =>
  error instanceof ApiError && error.status === 401;

/** Oturumdaki personeli sunucudan okur; personel ekranları bununla açılır. */
export function useStaffSession(): StaffSession {
  const [session, setSession] = useState<StaffSession>({ kind: "loading" });

  useEffect(() => {
    let active = true;
    fetchMe().then(
      (me) => active && setSession({ kind: "signedIn", me }),
      (error: unknown) =>
        active &&
        setSession(
          isSignedOut(error)
            ? { kind: "signedOut" }
            : { kind: "failed", message: errorMessage(error) },
        ),
    );
    return () => {
      active = false;
    };
  }, []);

  return session;
}
