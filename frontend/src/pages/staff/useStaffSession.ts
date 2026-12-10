import { useEffect, useState } from "react";
import { fetchMe, type MeOut } from "../../api/auth";
import { ApiError, errorMessage } from "../../api/client";
import { cacheJob, readCachedJob } from "../../sync/manager";

const ME_KEY = "me";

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
    const fail = (error: unknown) =>
      active &&
      setSession(
        isSignedOut(error)
          ? { kind: "signedOut" }
          : { kind: "failed", message: errorMessage(error) },
      );
    fetchMe().then(
      (me) => {
        void cacheJob(ME_KEY, me);
        if (active) setSession({ kind: "signedIn", me });
      },
      // Çevrimdışı: son oturumun personeli; sunucu geri gelince yeniden sorulur
      // ve oturum bitmişse 401 girişe döndürür (ADR-016, ADR-019).
      (error: unknown) =>
        error instanceof ApiError && error.status === 0
          ? readCachedJob<MeOut>(ME_KEY).then(
              (me) =>
                me
                  ? active && setSession({ kind: "signedIn", me })
                  : fail(error),
              () => fail(error),
            )
          : fail(error),
    );
    return () => {
      active = false;
    };
  }, []);

  return session;
}
