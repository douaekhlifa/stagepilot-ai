"""Architectures PyTorch entraînées depuis zéro : BiLSTM et Transformer encodeur."""
from __future__ import annotations

import torch
from torch import nn


class BiLSTMClassifier(nn.Module):
    """Embedding -> BiLSTM -> attention à score linéaire -> classification."""

    def __init__(self, vocab_size: int, n_classes: int, emb: int = 128, hidden: int = 128, dropout: float = 0.35):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, emb, padding_idx=0)
        self.lstm = nn.LSTM(emb, hidden, batch_first=True, bidirectional=True)
        self.attention = nn.Linear(2 * hidden, 1)
        self.dropout = nn.Dropout(dropout)
        self.out = nn.Linear(2 * hidden, n_classes)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        length = int(lengths.max())
        x = x[:, :length]
        packed = nn.utils.rnn.pack_padded_sequence(self.dropout(self.embedding(x)), lengths.cpu(),
                                                   batch_first=True, enforce_sorted=False)
        h, _ = nn.utils.rnn.pad_packed_sequence(self.lstm(packed)[0], batch_first=True, total_length=length)
        mask = torch.arange(length, device=x.device)[None] >= lengths[:, None].to(x.device)
        w = self.attention(h).squeeze(-1).masked_fill(mask, -1e9).softmax(-1)
        return self.out(self.dropout((w.unsqueeze(-1) * h).sum(1)))


class TransformerClassifier(nn.Module):
    """Embedding + position apprise -> encodeur multi-têtes -> moyenne masquée -> classification."""

    def __init__(self, vocab_size: int, n_classes: int, emb: int = 128, heads: int = 4, layers: int = 2,
                 max_len: int = 160, dropout: float = 0.2):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, emb, padding_idx=0)
        self.position = nn.Embedding(max_len, emb)
        nn.init.normal_(self.embedding.weight, std=0.02)
        nn.init.normal_(self.position.weight, std=0.02)
        layer = nn.TransformerEncoderLayer(emb, heads, emb * 4, dropout, activation="gelu",
                                           batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(emb)
        self.dropout = nn.Dropout(dropout)
        self.out = nn.Linear(emb, n_classes)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        length = int(lengths.max())
        x = x[:, :length]
        mask = torch.arange(length, device=x.device)[None] >= lengths[:, None].to(x.device)
        h = self.embedding(x) + self.position(torch.arange(length, device=x.device))[None]
        h = self.norm(self.encoder(self.dropout(h), src_key_padding_mask=mask))
        keep = (~mask).unsqueeze(-1).float()
        return self.out(self.dropout((h * keep).sum(1) / keep.sum(1)))


def build_model(kind: str, vocab_size: int, n_classes: int, **params) -> nn.Module:
    return {"bilstm": BiLSTMClassifier, "transformer": TransformerClassifier}[kind](vocab_size, n_classes, **params)
