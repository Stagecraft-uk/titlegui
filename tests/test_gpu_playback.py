# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest


def test_libmpv_opengl_render_api_if_display_available(sample_video: Path) -> None:
    pytest.importorskip("PySide6")
    if not os.environ.get("DISPLAY"):
        pytest.skip("No X11 display for OpenGL integration test")
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext, QSurfaceFormat
    from PySide6.QtOpenGL import QOpenGLFramebufferObject
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    if app.platformName() == "offscreen":
        pytest.skip("Qt offscreen platform does not provide an OpenGL drawable")
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    surface = QOffscreenSurface()
    surface.setFormat(fmt)
    surface.create()
    context = QOpenGLContext()
    context.setFormat(fmt)
    assert context.create()
    assert context.makeCurrent(surface)
    from titler.playback.libmpv import LibMpvBackend

    fbo = QOpenGLFramebufferObject(320, 180)
    assert fbo.isValid()
    backend = LibMpvBackend(
        audio_output="null",
        hwdec="no",
        render_api="opengl",
        proc_address_getter=lambda name: context.getProcAddress(name),
    )
    try:
        backend.open(str(sample_video))
        assert backend.wait_until_loaded(10.0)
        backend.play()
        time.sleep(0.35)
        backend.render_gl(fbo.handle(), 320, 180, flip_y=True)
        image = fbo.toImage()
        assert image.width() == 320 and image.height() == 180
        assert image.constBits() is not None
        first = bytes(image.constBits())
        assert any(first)
        time.sleep(0.25)
        backend.render_gl(fbo.handle(), 320, 180, flip_y=True)
        second = bytes(fbo.toImage().constBits())
        assert second != first
    finally:
        backend.close()
        context.doneCurrent()
