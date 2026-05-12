# -*- coding: utf-8 -*-
from odoo import models

PRINT_REPORT_NAME   = 'ais_dynamic_cheque_print.report_cheque_print'
PREVIEW_REPORT_NAME = 'ais_dynamic_cheque_print.report_cheque_preview'


class IrActionsReportCheque(models.Model):
    """
    Intercepts both the cheque PRINT and PREVIEW pipelines.

    The only reliable way to control per-record page size in Odoo is to
    patch the paperformat record that is linked to the report action
    BEFORE wkhtmltopdf is invoked, then restore it afterward.

    Key insight: `self` inside render_qweb_pdf IS the ir.actions.report
    record being rendered, so `self.report_name` and `self.paperformat_id`
    are always correct — no string-matching or ref lookups needed.
    """
    _inherit = 'ir.actions.report'

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _cheque_dims_from_transaction(self, res_ids):
        """Return (w_mm, h_mm) from the first cheque.transaction record."""
        try:
            rec = self.env['cheque.transaction'].sudo().browse(int(res_ids[0]))
            if rec.exists():
                tmpl = rec.cheque_book_id.cheque_template_id
                if tmpl and tmpl.page_width and tmpl.page_height:
                    return float(tmpl.page_width), float(tmpl.page_height)
        except Exception:
            pass
        return None, None

    def _cheque_dims_from_template(self, res_ids):
        """Return (w_mm, h_mm) from the first cheque.template record."""
        try:
            rec = self.env['cheque.template'].sudo().browse(int(res_ids[0]))
            if rec.exists() and rec.page_width and rec.page_height:
                return float(rec.page_width), float(rec.page_height)
        except Exception:
            pass
        return None, None

    def _patch_paperformat(self, pf, w_mm, h_mm):
        """
        Write exact cheque dims + zero margins/spacing to the paperformat
        record before wkhtmltopdf is invoked.
        Returns dict of previous values so the caller can restore them.

        header_spacing and disable_shrinking must be patched here too —
        even if they are set to 0/True in the XML record, a user or
        migration could change them in the DB, leaving footer whitespace.
        """
        saved = {
            'page_width':       pf.page_width,
            'page_height':      pf.page_height,
            'orientation':      pf.orientation,
            'margin_top':       pf.margin_top,
            'margin_bottom':    pf.margin_bottom,
            'margin_left':      pf.margin_left,
            'margin_right':     pf.margin_right,
            'header_spacing':   pf.header_spacing,
            'disable_shrinking':pf.disable_shrinking,
        }
        pf.sudo().write({
            'page_width':       w_mm,
            'page_height':      h_mm,
            # Portrait passes width/height as-is to wkhtmltopdf.
            # Landscape would swap them, producing the wrong page size.
            'orientation':      'Portrait',
            # All margins and header_spacing must be 0.
            # Any non-zero value adds whitespace that causes a blank page.
            'margin_top':       0,
            'margin_bottom':    0,
            'margin_left':      0,
            'margin_right':     0,
            'header_spacing':   0,
            # Prevent wkhtmltopdf from auto-shrinking content,
            # which can leave gap at the bottom.
            'disable_shrinking': True,
        })
        return saved

    # ------------------------------------------------------------------ #
    #  Override                                                            #
    # ------------------------------------------------------------------ #

    def render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        """
        `self` is always the ir.actions.report being rendered.
        We use self.report_name to identify our reports and
        self.paperformat_id to get the paperformat — no fragile lookups.
        """
        ids = res_ids or []

        # Resolve report name from self (most reliable) or report_ref
        report_name = self.report_name or ''
        if not report_name and isinstance(report_ref, str):
            report_name = report_ref

        is_print   = (report_name == PRINT_REPORT_NAME)
        is_preview = (report_name == PREVIEW_REPORT_NAME)

        if not (is_print or is_preview) or not ids:
            return super().render_qweb_pdf(report_ref, res_ids=res_ids, data=data)

        # Get dimensions
        if is_print:
            w_mm, h_mm = self._cheque_dims_from_transaction(ids)
        else:
            w_mm, h_mm = self._cheque_dims_from_template(ids)

        # Get the paperformat directly from self — always correct
        pf = self.sudo().paperformat_id
        if not pf:
            # Fallback: try the print action's paperformat
            try:
                pf = self.env.ref(
                    'ais_dynamic_cheque_print.action_report_cheque_print',
                    raise_if_not_found=False,
                ).sudo().paperformat_id
            except Exception:
                pf = None

        saved = {}
        if pf and w_mm and h_mm:
            saved = self._patch_paperformat(pf, w_mm, h_mm)

        try:
            return super().render_qweb_pdf(report_ref, res_ids=res_ids, data=data)
        finally:
            if saved and pf:
                pf.sudo().write(saved)
