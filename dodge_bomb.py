import math
import os
import random
import sys
import time
import pygame as pg


WIDTH, HEIGHT = 1100, 650
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数: こうかとんRectかばくだんRect
    戻り値: タプル(横方向判定結果, 縦方向判定結果)
    画面内ならTrue, 画面外ならFalse
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:  
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom: 
        tate = False 
    return yoko, tate

def gameover(screen: pg.Surface, tmr: int) -> None:
    """
    ゲームオーバー時に画面をブラックアウトし、
    泣いているこうかとん画像、「Game Over」、生存時間リザルトを5秒間表示する関数
    引数 screen: 画面Surface
    引数 tmr: ゲームオーバー時のフレーム経過数
    """
    bo_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(bo_img, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
    bo_img.set_alpha(200)

    fonto = pg.font.Font(None, 80)
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
    bo_img.blit(txt, txt_rct)

    sub_fonto = pg.font.Font(None, 50)
    score_txt = sub_fonto.render(f"Survival Time: {tmr / 50:.1f}s", True, (255, 255, 0))
    score_rct = score_txt.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40))
    bo_img.blit(score_txt, score_rct)

    cry_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 0.9)
    cry_rct_l = cry_img.get_rect(center=(WIDTH // 2 - 220, HEIGHT // 2 - 40))
    cry_rct_r = cry_img.get_rect(center=(WIDTH // 2 + 220, HEIGHT // 2 - 40))
    bo_img.blit(cry_img, cry_rct_l)
    bo_img.blit(cry_img, cry_rct_r)

    screen.blit(bo_img, (0, 0))
    pg.display.update()
    time.sleep(5)


def draw_score(screen: pg.Surface, tmr: int) -> None:
    """
    画面左上に現在の生存時間（秒）をリアルタイム描画する関数
    引数 screen: 画面Surface
    引数 tmr: 現在のフレーム経過数
    """
    fonto = pg.font.Font(None, 45)
    sec = tmr / 50
    shadow = fonto.render(f"Time: {sec:.1f}s", True, (0, 0, 0))
    txt = fonto.render(f"Time: {sec:.1f}s", True, (255, 255, 255))
    screen.blit(shadow, (22, 22))
    screen.blit(txt, (20, 20))

def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    サイズの異なる爆弾Surfaceを要素とするリストと加速度リストを返す関数
    戻り値: タプル(爆弾Surfaceのリスト, 加速度のリスト)
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs

def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量の合計値タプルをキー、対応する画像Surfaceを値とした辞書を返す関数
    戻り値: 辞書(キー: 移動量タプル, 値: 回転・反転したこうかとんSurface)
    """
    kk_img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_img = pg.transform.flip(kk_img0, True, False)  # 右向きベース画像
    return {
        (0, 0): kk_img0,
        (-5, 0): kk_img0,
        (-5, -5): pg.transform.rotozoom(kk_img0, -45, 1.0),
        (0, -5): pg.transform.rotozoom(kk_img, 90, 1.0),
        (+5, -5): pg.transform.rotozoom(kk_img, 45, 1.0),
        (+5, 0): kk_img,
        (+5, +5): pg.transform.rotozoom(kk_img, -45, 1.0),
        (0, +5): pg.transform.rotozoom(kk_img, -90, 1.0),
        (-5, +5): pg.transform.rotozoom(kk_img0, 45, 1.0),
    }

def calc_orientation(org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    orgから見てdstがある方向ベクトルを正規化して返す関数
    距離が300未満の場合は慣性としてcurrent_xyをそのまま返す
    引数 org: 爆弾Rect
    引数 dst: こうかとんRect
    引数 current_xy: 現在の移動方向ベクトル
    戻り値: 移動すべき方向ベクトル(vx, vy)
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx ** 2 + dy ** 2)
    if norm < 300:
        return current_xy
    vx = dx / norm * math.sqrt(50)
    vy = dy / norm * math.sqrt(50)
    return vx, vy

def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    clock = pg.time.Clock()
    tmr = 0

    DELTA = {
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }

    bb_imgs, bb_accs = init_bb_imgs()
    bb_rct = bb_imgs[0].get_rect()
    bb_rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
    vx, vy = +5, +5

    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return
        if kk_rct.colliderect(bb_rct):
            gameover(screen, tmr)
            return
        screen.blit(bg_img, [0, 0])

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        kk_img = kk_imgs[tuple(sum_mv)]
        screen.blit(kk_img, kk_rct)

        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        avx = vx * bb_accs[min(tmr // 500, 9)]
        avy = vy * bb_accs[min(tmr // 500, 9)]
        bb_img = bb_imgs[min(tmr // 500, 9)]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height
        bb_rct.move_ip(avx, avy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:
          vx *= -1
        if not tate:
          vy *= -1
        screen.blit(bb_img, bb_rct)
        draw_score(screen, tmr)

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()