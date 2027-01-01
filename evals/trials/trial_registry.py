"""List the trials the bench knows, by name."""

from trials import generalist_trial
from trials.trial import Trial

TRIALS: dict[str, Trial] = {
    trial.name: trial for trial in (generalist_trial.THE_TRIAL,)
}
# The words that mark a trial's run folder, each before the rep.
FOLDER_WORDS = tuple(trial.word for trial in TRIALS.values())
