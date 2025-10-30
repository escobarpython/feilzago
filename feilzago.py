# Jogo do PIO -- navezinhas que sigam o estilo do jogo da navezinha padrao mas com algumas coisas a mais 
# TODO: add sprite do AG com a boca aberta


import math
import random
import sys
import pygame

LARGURA = 900
ALTURA = 600
FPS = 60

pygame.init()
pygame.display.set_caption("As Aventuras Matematicas de Feil Zago")
TELA = pygame.display.set_mode((LARGURA, ALTURA))
RELOGIO = pygame.time.Clock()
pygame.mouse.set_visible(False)

FONTE_GRANDE = pygame.font.SysFont("arial", 36, bold=True)
FONTE_MEDIA = pygame.font.SysFont("arial", 28)
FONTE_PEQUENA = pygame.font.SysFont("arial", 22)

COR_FUNDO = (10, 10, 25)
COR_NAVE = (120, 180, 255)
COR_MIRA = (240, 240, 240)
COR_COMETA = (255, 140, 80)
COR_CORRETO = (80, 220, 120)
COR_ERRADO = (230, 70, 70)
COR_FUMACA = (180, 180, 180)
COR_UI = (200, 200, 220)

LINHA_Y = ALTURA - 100

def texto(surface, conteudo, fonte, cor, centro):
    s = fonte.render(conteudo, True, cor)
    r = s.get_rect(center=centro)
    surface.blit(s, r)

class Mira:
    def __init__(self):
        self.x, self.y = pygame.mouse.get_pos()

    def update(self, mouse_pos):
        self.x, self.y = mouse_pos

    def draw(self, surface):
        pygame.draw.circle(surface, COR_MIRA, (self.x, self.y), 14, 2)
        pygame.draw.line(surface, COR_MIRA, (self.x - 18, self.y), (self.x + 18, self.y), 2)
        pygame.draw.line(surface, COR_MIRA, (self.x, self.y - 18), (self.x, self.y + 18), 2)

class Particula:
    def __init__(self, x, y, cor, raio=2, vida=24, vx=0.0, vy=0.0, grav=0.0, fade=True):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.vida = vida
        self.vida_max = vida
        self.cor = cor
        self.raio = raio
        self.grav = grav
        self.fade = fade

    def update(self):
        self.vy += self.grav
        self.x += self.vx
        self.y += self.vy
        self.vida -= 1

    def draw(self, surface):
        if self.vida <= 0:
            return
        alfa = max(30, int(255 * (self.vida / self.vida_max))) if self.fade else 255
        s = pygame.Surface((self.raio * 2, self.raio * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.cor, alfa), (self.raio, self.raio), self.raio)
        surface.blit(s, (int(self.x - self.raio), int(self.y - self.raio)))

class Cometa:
    def __init__(self, x, y, vel, texto_resp, correta):
        self.x = x
        self.y = y
        self.vel = vel
        self.texto = texto_resp
        self.correta = correta
        self.raio = 34
        self.vivo = True

    def update(self):
        self.y += self.vel
        if self.y - self.raio > ALTURA + 10:
            self.vivo = False

    def draw(self, surface):
        pygame.draw.circle(surface, COR_COMETA, (int(self.x), int(self.y)), self.raio)
        pygame.draw.rect(surface, (230, 210, 190), pygame.Rect(self.x - 36, self.y + 8, 72, 8))
        ts = FONTE_PEQUENA.render(self.texto, True, (20, 20, 20))
        tr = ts.get_rect(center=(self.x, self.y))
        surface.blit(ts, tr)

    def clicou(self, pos):
        dx = pos[0] - self.x
        dy = pos[1] - self.y
        return dx * dx + dy * dy <= self.raio * self.raio

class Nave:
    def __init__(self):
        self.x = LARGURA // 2
        self.y = LINHA_Y
        self.vx = 0.0
        self.raio_colisao = 26
        self.fumaca_nivel = 0
        self.hurt_cooldown = 0
        self.k = 12.0
        self.c = 6.0
        self.vel_max = 900.0

    def update(self, dt_ms, mouse_x):
        dt = max(1e-3, dt_ms / 1000.0)
        dx = mouse_x - self.x
        ax = self.k * dx - self.c * self.vx
        self.vx += ax * dt
        if abs(self.vx) > self.vel_max:
            self.vx = math.copysign(self.vel_max, self.vx)
        self.x += self.vx * dt
        self.x = max(40, min(LARGURA - 40, self.x))
        self.y = LINHA_Y
        if self.hurt_cooldown > 0:
            self.hurt_cooldown -= dt_ms

    def draw(self, surface):
        base = 26
        h = 30
        pontos = [
            (self.x, self.y - h),
            (self.x - base, self.y + h),
            (self.x + base, self.y + h)
        ]
        pygame.draw.polygon(surface, COR_NAVE, pontos)
        pygame.draw.circle(surface, (180, 220, 255), (int(self.x), int(self.y - 6)), 7)

    def emitir_fumaca(self, particulas):
        if self.fumaca_nivel <= 0:
            return
        qtd = 1 + self.fumaca_nivel * 2
        for _ in range(qtd):
            ang = random.uniform(math.pi * 0.9, math.pi * 1.1)
            vel = random.uniform(0.6, 1.6) + self.fumaca_nivel * 0.2
            vx = math.cos(ang) * vel
            vy = math.sin(ang) * vel
            r = random.randint(3, 6 + self.fumaca_nivel)
            vida = random.randint(24, 40 + 8 * self.fumaca_nivel)
            particulas.append(Particula(self.x, self.y + 20, COR_FUMACA, raio=r, vida=vida, vx=vx, vy=vy, grav=-0.01, fade=True))

class GeradorDeQuestoes:
    def __init__(self):
        self.nivel = 1
        self.random = random.Random()

    def intervalo_operando(self):
        if self.nivel <= 1:
            return 0, 10
        if self.nivel == 2:
            return 0, 20
        if self.nivel == 3:
            return 0, 40
        if self.nivel == 4:
            return 0, 60
        return 0, 100

    def escolher_operacao(self):
        if self.nivel == 1:
            ops = ["+", "-"]
        elif self.nivel == 2:
            ops = ["+", "-", "×"]
        else:
            ops = ["+", "-", "×", "÷"]
        return self.random.choice(ops)

    def gerar_operandos(self, op):
        lo, hi = self.intervalo_operando()
        a = self.random.randint(lo, hi)
        b = self.random.randint(lo, hi)
        if op == "-":
            if a < b:
                a, b = b, a
        if op == "÷":
            b = self.random.randint(1, max(1, hi // 2))
            q = self.random.randint(1, max(1, hi // 2))
            a = b * q
        return a, b

    def calcular(self, a, b, op):
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "×": return a * b
        if op == "÷": return a // b if b != 0 else 0
        return 0

    def distratores(self, correta, a, b, op):
        ds = set()
        tent = 0
        while len(ds) < 3 and tent < 100:
            tent += 1
            if op == "+": cand = correta + random.choice([-3, -2, -1, 1, 2, 3])
            elif op == "-":
                erro = a + b
                cand = random.choice([erro, correta + random.choice([-3, -1, 1, 3])])
            elif op == "×":
                erro = a + b
                cand = random.choice([erro, correta + random.choice([-a, -b, a, b, -3, 3])])
            else:
                erro = a - b
                cand = random.choice([erro, correta + random.choice([-2, -1, 1, 2])])
            if cand != correta:
                ds.add(cand)
        return list(ds)

    def questao(self):
        op = self.escolher_operacao()
        a, b = self.gerar_operandos(op)
        correta = self.calcular(a, b, op)
        enunciado = f"Calcule {a} {op} {b}"
        alternativas = [correta] + self.distratores(correta, a, b, op)
        random.shuffle(alternativas)
        if op == "+": explicacao = f"Some {a} e {b} e obtenha {correta}"
        elif op == "-": explicacao = f"Subtraia {b} de {a} e obtenha {correta}"
        elif op == "×": explicacao = f"Multiplique {a} por {b} e obtenha {correta}"
        else: explicacao = f"Divida {a} por {b} e obtenha {correta}"
        return enunciado, str(correta), [str(x) for x in alternativas], explicacao

class Jogo:
    def __init__(self):
        self.nave = Nave()
        self.mira = Mira()
        self.gerador = GeradorDeQuestoes()
        self.cometas = []
        self.particulas = []
        self.pontos = 0
        self.vidas = 3
        self.combo = 0
        self.acertos_consecutivos = 0
        self.vel_base = 0.9
        self.enunciado = ""
        self.correta = ""
        self.explicacao = ""
        self.estado = "inicio"
        self.explodiu = False
        self.nova_rodada()

    def aumentar_dificuldade_se_necessario(self):
        if self.acertos_consecutivos >= 3:
            self.acertos_consecutivos = 0
            self.gerador.nivel = min(6, self.gerador.nivel + 1)
            self.vel_base += 0.15

    def nova_rodada(self):
        self.cometas.clear()
        self.enunciado, self.correta, alternativas, self.explicacao = self.gerador.questao()
        posicoes = [LARGURA * 0.2, LARGURA * 0.4, LARGURA * 0.6, LARGURA * 0.8]
        random.shuffle(posicoes)
        velocidade = self.vel_base + self.gerador.nivel * 0.15
        for i, alt in enumerate(alternativas):
            self.cometas.append(Cometa(posicoes[i], -40, velocidade, alt, alt == self.correta))

    def click(self, pos):
        if self.estado != "jogando":
            return
        for c in self.cometas:
            if c.vivo and c.clicou(pos):
                c.vivo = False
                for _ in range(24):
                    cor = COR_CORRETO if c.correta else COR_ERRADO
                    ang = random.uniform(0, 2 * math.pi)
                    vel = random.uniform(1.0, 3.2)
                    self.particulas.append(Particula(c.x, c.y, cor, raio=2, vida=random.randint(16, 28), vx=math.cos(ang)*vel, vy=math.sin(ang)*vel))
                if c.correta:
                    self.combo += 1
                    self.acertos_consecutivos += 1
                    ganho = 80 * self.gerador.nivel + 15 * self.combo
                    self.pontos += ganho
                    self.aumentar_dificuldade_se_necessario()
                else:
                    self.registrar_dano()
                break
        if not any(c.vivo and c.correta for c in self.cometas):
            pygame.time.set_timer(pygame.USEREVENT + 1, 600, loops=1)

    def registrar_dano(self):
        if self.nave.hurt_cooldown > 0:
            return
        self.combo = 0
        self.acertos_consecutivos = 0
        self.vidas -= 1
        self.nave.fumaca_nivel = 3 - self.vidas
        self.nave.hurt_cooldown = 900
        for _ in range(40):
            ang = random.uniform(-math.pi, 0)
            vel = random.uniform(0.5, 2.5)
            self.particulas.append(Particula(self.nave.x, self.nave.y + 10, COR_FUMACA, raio=random.randint(3, 7), vida=random.randint(28, 46), vx=math.cos(ang)*vel, vy=math.sin(ang)*vel, grav=-0.01, fade=True))
        if self.vidas <= 0:
            self.explodir_nave()

    def explodir_nave(self):
        if self.explodiu:
            return
        self.explodiu = True
        for _ in range(140):
            ang = random.uniform(0, 2 * math.pi)
            vel = random.uniform(1.0, 4.0)
            cor = random.choice([(255, 200, 120), (255, 160, 80), (255, 90, 60), (220, 220, 220)])
            r = random.randint(2, 4)
            self.particulas.append(Particula(self.nave.x, self.nave.y, cor, raio=r, vida=random.randint(24, 60), vx=math.cos(ang)*vel, vy=math.sin(ang)*vel, grav=0.02, fade=True))
        self.estado = "gameover"

    def colisao_nave_com_cometa(self, cometa):
        dx = cometa.x - self.nave.x
        dy = cometa.y - self.nave.y
        dist2 = dx*dx + dy*dy
        raio = cometa.raio + self.nave.raio_colisao
        return dist2 <= raio * raio

    def update(self, dt):
        if self.estado != "jogando":
            return
        mouse_x, mouse_y = pygame.mouse.get_pos()
        self.mira.update((mouse_x, mouse_y))
        self.nave.update(dt, mouse_x)

        for c in self.cometas:
            if c.vivo:
                c.update()
                if self.colisao_nave_com_cometa(c):
                    c.vivo = False
                    self.registrar_dano()

        self.cometas = [c for c in self.cometas if c.vivo]

        self.nave.emitir_fumaca(self.particulas)

        for p in self.particulas:
            p.update()
        self.particulas = [p for p in self.particulas if p.vida > 0]

        if len(self.cometas) == 0 and self.estado == "jogando":
            self.nova_rodada()

    def draw_ui(self):
        texto(TELA, f"Pontos {self.pontos}", FONTE_PEQUENA, COR_UI, (90, 24))
        texto(TELA, f"Vidas {self.vidas}", FONTE_PEQUENA, COR_UI, (90, 52))
        texto(TELA, f"Combo x{self.combo}", FONTE_PEQUENA, COR_UI, (90, 80))
        texto(TELA, f"Nivel {self.gerador.nivel}", FONTE_PEQUENA, COR_UI, (90, 108))
        texto(TELA, self.enunciado, FONTE_MEDIA, COR_UI, (LARGURA // 2, 40))

    def draw(self):
        TELA.fill(COR_FUNDO)
        for p in self.particulas:
            p.draw(TELA)
        for c in self.cometas:
            c.draw(TELA)
        self.nave.draw(TELA)
        self.mira.draw(TELA)
        self.draw_ui()
        if self.estado == "inicio":
            texto(TELA, "As Aventuras Matematicas de Feil Zago", FONTE_GRANDE, COR_UI, (LARGURA // 2, ALTURA // 2 - 20))
            texto(TELA, "Clique com o mouse para comecar", FONTE_MEDIA, COR_UI, (LARGURA // 2, ALTURA // 2 + 30))
        if self.estado == "gameover":
            texto(TELA, "Fim de jogo", FONTE_GRANDE, COR_UI, (LARGURA // 2, ALTURA // 2 - 10))
            texto(TELA, f"Pontuacao {self.pontos}", FONTE_MEDIA, COR_UI, (LARGURA // 2, ALTURA // 2 + 30))
            texto(TELA, "Clique para reiniciar", FONTE_PEQUENA, COR_UI, (LARGURA // 2, ALTURA // 2 + 70))

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.estado == "inicio":
                self.estado = "jogando"
            elif self.estado == "gameover":
                self.__init__()
            else:
                self.click(pygame.mouse.get_pos())
        if e.type == pygame.USEREVENT + 1:
            self.nova_rodada()

def main():
    jogo = Jogo()
    while True:
        dt = RELOGIO.tick(FPS)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            jogo.handle_event(e)
        jogo.update(dt)
        jogo.draw()
        pygame.display.flip()

if __name__ == "__main__":
    main()
