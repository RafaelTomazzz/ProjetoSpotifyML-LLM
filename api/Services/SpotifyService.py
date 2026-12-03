import base64
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from dotenv import load_dotenv

load_dotenv()


def _print_rate_limit_response(error: HTTPError) -> None:
    retry_after = error.headers.get("Retry-After") if error.headers else None
    response_body = error.read().decode("utf-8", errors="replace").strip()
    print(
        "Spotify retornou HTTP 429. "
        f"Retry-After: {retry_after or 'não informado'}",
        flush=True,
    )
    print(
        f"Resposta da API: {response_body or '(corpo vazio)'}",
        flush=True,
    )


class SpotifyService:
    def __init__(self):
        self.base_url = os.getenv("SPOTIFY_BASE_URL")
        self.client_id = os.getenv("SPOTIFY_CLIENT_ID")
        self.client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
        self.access_token = None
        self.token_expires_at = 0

        if not self.base_url:
            raise ValueError("A variável SPOTIFY_BASE_URL não está configurada.")
        if not self.client_id:
            raise ValueError("A variável SPOTIFY_CLIENT_ID não está configurada.")
        if not self.client_secret:
            raise ValueError("A variável SPOTIFY_CLIENT_SECRET não está configurada.")

    def _get_access_token(self) -> str:
        if self.access_token and time.monotonic() < self.token_expires_at:
            return self.access_token

        credentials = f"{self.client_id}:{self.client_secret}".encode("utf-8")
        encoded_credentials = base64.b64encode(credentials).decode("ascii")
        request = Request(
            "https://accounts.spotify.com/api/token",
            data=urlencode({"grant_type": "client_credentials"}).encode("ascii"),
            headers={
                "Authorization": f"Basic {encoded_credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=10) as response:
                token_data = json.load(response)
        except HTTPError as error:
            if error.code == 429:
                _print_rate_limit_response(error)
            raise RuntimeError(
                f"A autenticação do Spotify retornou HTTP {error.code}."
            ) from error
        except URLError as error:
            raise RuntimeError(
                "Não foi possível conectar ao serviço de autenticação do Spotify."
            ) from error

        access_token = token_data.get("access_token")
        if not access_token:
            raise RuntimeError("A resposta de autenticação não contém um access token.")

        expires_in = token_data.get("expires_in")
        if not isinstance(expires_in, (int, float)) or expires_in <= 0:
            raise RuntimeError("A resposta de autenticação contém validade inválida.")

        self.access_token = access_token
        self.token_expires_at = time.monotonic() + max(0, expires_in - 60)
        return access_token

    def getTrackById(self, track_id: str) -> dict:
        if not track_id or not track_id.strip():
            raise ValueError("O ID da track não pode ser vazio.")

        url = f"{self.base_url.rstrip('/')}/tracks/{quote(track_id, safe='')}"
        request = Request(
            url,
            headers={"Authorization": f"Bearer {self._get_access_token()}"},
        )

        retryable_statuses = {429, 500, 502, 503, 504}
        for attempt in range(3):
            try:
                with urlopen(request, timeout=10) as response:
                    return json.load(response)
            except HTTPError as error:
                if error.code == 429:
                    _print_rate_limit_response(error)
                if error.code not in retryable_statuses or attempt == 2:
                    raise RuntimeError(
                        f"A API do Spotify retornou HTTP {error.code} "
                        "ao buscar a track."
                    ) from error

                retry_after = error.headers.get("Retry-After") if error.headers else None
                try:
                    delay = max(0, int(retry_after))
                except (TypeError, ValueError):
                    delay = 2**attempt

                error.close()
                time.sleep(delay)
            except URLError as error:
                raise RuntimeError(
                    "Não foi possível conectar à API do Spotify."
                ) from error
