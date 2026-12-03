import React, { useState } from 'react';
import { api } from '../api';
import { Logo, Erro } from '../components/ui';

export default function Auth({ aoEntrar }) {
  const [modo, setModo] = useState('login');
  const [nome, setNome] = useState('');
  const [login, setLogin] = useState('');
  const [senha, setSenha] = useState('');
  const [erro, setErro] = useState('');
  const [carregando, setCarregando] = useState(false);
  const cadastro = modo === 'cadastro';

  async function enviar(e) {
    e.preventDefault();
    setErro('');
    if (cadastro && senha.length < 6) { setErro('A senha precisa ter ao menos 6 caracteres.'); return; }
    setCarregando(true);
    try {
      if (cadastro) await api.cadastrar(nome.trim() || login.trim(), login.trim(), senha);
      aoEntrar(await api.login(login.trim(), senha));
    } catch (err) {
      setErro(err.message);
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="auth-wrap">
      <form className="auth-card" onSubmit={enviar}>
        <div className="text-center mb-4">
          <Logo size="2.4rem" />
          <div className="text-muted-2 mt-1">Descubra músicas conversando com a IA</div>
        </div>
        <h5 className="fw-bold mb-3">{cadastro ? 'Crie sua conta' : 'Entrar no MusicAI'}</h5>
        {cadastro && (
          <div className="mb-3">
            <label className="form-label" htmlFor="nome">Nome</label>
            <input id="nome" className="form-control form-control-lg" value={nome}
              onChange={(e) => setNome(e.target.value)} placeholder="Como devemos te chamar?" autoComplete="name" />
          </div>
        )}
        <div className="mb-3">
          <label className="form-label" htmlFor="login">Usuário</label>
          <input id="login" className="form-control form-control-lg" value={login} required
            onChange={(e) => setLogin(e.target.value)} placeholder="seu_usuario" autoComplete="username" />
        </div>
        <div className="mb-3">
          <label className="form-label" htmlFor="senha">Senha</label>
          <input id="senha" type="password" className="form-control form-control-lg" value={senha} required
            onChange={(e) => setSenha(e.target.value)} placeholder={cadastro ? 'Mínimo 6 caracteres' : 'Sua senha'}
            autoComplete={cadastro ? 'new-password' : 'current-password'} />
        </div>
        {erro && <Erro mensagem={erro} />}
        <button className="btn btn-accent w-100 mt-2" disabled={carregando || !login || !senha}>
          {carregando ? 'Aguarde…' : cadastro ? 'Criar conta' : 'Entrar'}
        </button>
        <hr className="border-secondary my-4" />
        <div className="text-center text-muted-2">
          {cadastro ? 'Já tem conta?' : 'Não tem conta?'}{' '}
          <button type="button" className="btn btn-link text-accent fw-bold p-0 align-baseline"
            onClick={() => { setModo(cadastro ? 'login' : 'cadastro'); setErro(''); }}>
            {cadastro ? 'Entrar' : 'Cadastre-se'}
          </button>
        </div>
      </form>
    </div>
  );
}
