"""The hands — pure-Python tool modules.

Rule: nothing in this package calls the DeepSeek API. Nothing makes network
calls that involve arithmetic decisions. Anything that computes a number lives
in calculator.py, gst.py, reports.py, or common/money.py.
"""
