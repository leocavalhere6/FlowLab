"use client";

export default function WorkspaceError({
  error,
  reset,
}: Readonly<{ error: Error & { digest?: string }; reset: () => void }>) {
  return (
    <main className="error-screen">
      <div className="error-mark">!</div>
      <div className="eyebrow">WORKSPACE INDISPONÍVEL</div>
      <h1>Não foi possível carregar esta área.</h1>
      <p>{error.message || "Verifique se a API está disponível e tente novamente."}</p>
      <button className="button primary" type="button" onClick={reset}>Tentar novamente</button>
    </main>
  );
}
