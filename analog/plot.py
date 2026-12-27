"""Generate the local comparison plate from the traces used for error metrics."""
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


def compare(traces, actual, ideal, folder):
    navy, teal, orange = '#17364a', '#007d78', '#bc471b'
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': navy,
                         'axes.labelcolor': navy, 'xtick.color': navy, 'ytick.color': navy,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#a9b9bc', 'axes.titleweight': 'bold'})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.5), facecolor='#fcfbf6')
    fig.subplots_adjust(left=.081, right=.96, top=.795, bottom=.115, hspace=.54, wspace=.23)
    fig.text(.06, .945, 'LLRV     /     REEVES REAC     +     MIT 16.895J', size=10, weight='bold', color=teal)
    fig.text(.06, .884, 'How closely does the analog loop follow the Python model?',
             size=22, weight='bold')
    fig.legend([Line2D([], [], lw=w, color=c, ls=ls) for c, w, ls in
                [(navy, 3.4, '-'), (teal, 1.6, '--'), (orange, 1.35, '-')]],
               ['Python reference', 'LTspice · matched gains', 'LTspice · printed pot settings'],
               ncol=3, frameon=False, loc='upper left', bbox_to_anchor=(.055,.87))
    for ax in axes.flat:
        ax.set_facecolor('#fcfbf6')
        ax.grid(axis='y', color='#dce4e3', linewidth=.8)
        ax.set_xlabel('Time (s)')
    def overlay(ax, mode, title, ylabel, start, end):
        a = traces[mode]
        keep = (a['time'] >= start) & (a['time'] <= end)
        for key, color, width, ls in [('python', navy, 3.4, '-'), ('settings', orange, 1.5, '-'),
                                     ('matched', teal, 1.7, '--')]:
            ax.plot(a['time'][keep], a[key][keep], color=color, linewidth=width, ls=ls)
        ax.set_xlim(start, end)
        ax.set_title(title, loc='left', pad=10)
        ax.set_ylabel(ylabel)
    overlay(axes[0,0], 'rate', '01   Rate command without pilot', 'Normalized rate', .8, 3.2)
    overlay(axes[0,1], 'pilot', '02   Attitude command with pilot', 'Normalized attitude', 0, 12)
    overlay(axes[1,0], 'pilot', '03   Sustained oscillation at late times', 'Normalized attitude', 97, 100)
    ax = axes[1,1]
    a = traces['pilot']
    for k, label, c in [('matched', '500 µs', teal), ('refined', '250 µs', navy)]:
        # Preserve peaks of the error in each successive one-second interval.
        y = np.abs(a[k][:-1] - a['python'][:-1]).reshape(100, -1).max(axis=1)
        ax.plot(np.arange(100)+.5, y, color=c, lw=1.7, label=label)
    ax.set_title('04   Peak attitude error in each second', loc='left', pad=10)
    ax.set_ylabel('Absolute error')
    ax.set_xlim(0, 100)
    ax.ticklabel_format(axis='y', style='sci', scilimits=(-2,2))
    ax.legend(title='Max. LTspice step', loc='best', frameon=True, edgecolor='none')
    fig.text(.06, .033, 'Unit steps at 1 s. Both circuits use the MIT control law. Bell’s patch supplies the pitch dynamics. Traces overlap at this scale.', size=10)
    fig.savefig(folder/'comparison.png', dpi=160)
    plt.close(fig)
    t = np.linspace(0, 6, actual.shape[1])
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), facecolor='#fcfbf6')
    fig.subplots_adjust(left=.089, right=.96, top=.82, bottom=.125, hspace=.52, wspace=.23)
    fig.text(.07,.92,'Bell’s six-axis simulation   /   pulse-pair test',size=21,weight='bold')
    fig.text(.07,.865, 'Solid lines show LTspice. Circles show the independent integration of Table IV-3 at 0.3 s intervals.',size=11)
    for i, (ax, title, names, unit) in enumerate(zip(axes.flat,
            ['Body rates', 'Euler angles', 'Earth-frame velocity', 'Earth-frame displacement'],
            [('p','q','r'),('Roll','Pitch','Yaw'),('North','East','Down'),('North','East','Down')],
            ['rad/s','deg','ft/s','ft'])):
        ax.set_facecolor('#fcfbf6')
        ax.grid(axis='y',color='#dce4e3')
        ax.set_title(title,loc='left')
        ax.set_xlabel('Time (s)')
        ax.set_ylabel(unit)
        ax.set_xlim(0, 6)
        scale = 180 / np.pi if i == 1 else 1
        for j, color in enumerate([navy, teal, orange]):
            ax.plot(t, actual[3*i+j]*scale, lw=1.9, color=color, label=names[j])
            ax.plot(t[::300], ideal[3*i+j,::300]*scale, 'o', ms=4, mec=color, mfc='none')
        ax.legend(loc='best', ncol=3, frameon=False, fontsize=9)
    fig.text(.07,.032,'Equal inertias, zero static margin, constant lift. Synthetic input sequence. Positive vertical displacement is downward.', size=10)
    fig.savefig(folder/'six-axis.png',dpi=150)
    plt.close(fig)
